/**
 * MAIORIS.NET : copie d'une demande vers l'application MAIORIS (back-office, POST /api/ingest).
 *
 * La copie part APRÈS le traitement existant (e-mail, base D1) et ne le modifie jamais :
 *  - elle n'est jamais attendue par le visiteur (waitUntil) ;
 *  - elle ne lève jamais d'erreur ;
 *  - sans configuration, elle ne fait rien (le site continue de fonctionner comme avant).
 *
 * Secrets à définir dans Cloudflare Pages (type Secret) :
 *   APP_ACCESS_CLIENT_ID, APP_ACCESS_CLIENT_SECRET   jeton de service Cloudflare Access de l'application
 * Optionnel : APP_INGEST_URL (par défaut https://app.maioris.net/api/ingest)
 *
 * L'application déduplique sur (source, external_id) : un nouvel essai ne crée jamais de seconde demande.
 * Seuls les champs utiles au traitement commercial sont copiés. Les réponses détaillées et le rapport d'un diagnostic
 * restent dans la base du site.
 */
const DEFAULT_URL = "https://app.maioris.net/api/ingest";
const ATTEMPTS = 3;
const TIMEOUT_MS = 8000;
const PAYLOAD_MAX = 7000; // l'application refuse au-delà de 8000 caractères sérialisés

const txt = (v, max) => String(Array.isArray(v) ? v.join(", ") : v ?? "").replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/g, " ").trim().slice(0, max);

/** Retire les valeurs vides et borne la taille ; renvoie undefined si rien ne reste. */
function compact(obj) {
  const out = {};
  for (const [k, v] of Object.entries(obj || {})) {
    if (v === null || v === undefined || v === "") continue;
    out[k] = typeof v === "string" ? txt(v, 1000) : v;
  }
  if (!Object.keys(out).length) return undefined;
  return JSON.stringify(out).length > PAYLOAD_MAX ? { tronque: true } : out;
}

/** Construit le corps accepté par /api/ingest (liste blanche : l'application refuse tout champ inconnu). */
export function buildBody({ source, lang, name, email, org, message, payload }) {
  const body = {
    source,
    external_id: crypto.randomUUID(),
    lang: lang === "en" ? "en" : "fr",
    email: txt(email, 254).toLowerCase(),
  };
  const n = txt(name, 200); if (n) body.name = n;
  const o = txt(org, 200); if (o) body.org = o;
  const m = txt(message, 5000); if (m) body.message = m;
  const p = compact(payload); if (p) body.payload = p;
  return body;
}

/** Envoie la copie. Ne lève jamais d'erreur ; renvoie { sent, reason?, status? } (utile aux tests). */
export async function sendToApp(env, input, fetchImpl = fetch) {
  try {
    if (!env || !env.APP_ACCESS_CLIENT_ID || !env.APP_ACCESS_CLIENT_SECRET) return { sent: false, reason: "config" };
    const body = buildBody(input);
    let status = 0;
    for (let i = 0; i < ATTEMPTS; i++) {
      try {
        const r = await fetchImpl(env.APP_INGEST_URL || DEFAULT_URL, {
          method: "POST",
          headers: {
            "content-type": "application/json",
            "CF-Access-Client-Id": env.APP_ACCESS_CLIENT_ID,
            "CF-Access-Client-Secret": env.APP_ACCESS_CLIENT_SECRET,
          },
          body: JSON.stringify(body),
          signal: AbortSignal.timeout(TIMEOUT_MS),
        });
        status = r.status;
        if (status === 200 || status === 201) return { sent: true, status };
        if (status < 500) break; // refus définitif : inutile de réessayer
      } catch { /* réseau : nouvel essai avec le même external_id */ }
    }
    console.error("app-forward: copie non transmise", input && input.source, status || "réseau");
    return { sent: false, reason: "refus", status };
  } catch (e) {
    console.error("app-forward: erreur inattendue", e && e.message);
    return { sent: false, reason: "erreur" };
  }
}

/** Planifie l'envoi sans retarder la réponse au visiteur. */
export function forwardToApp({ env, waitUntil }, input) {
  const p = sendToApp(env, input);
  if (typeof waitUntil === "function") waitUntil(p);
  return p;
}

/* Correspondances champ par champ, une par formulaire. */
export const fromContact = (f) => ({
  source: "contact", lang: f.lang, name: f.name, email: f.email, org: f.organisation, message: f.context,
  payload: { fonction: f.role, secteur: f.sector, pays: f.country, enjeux: f.challenges, accompagnement: f.support, budget: f.budget, telephone: f.phone },
});
export const fromPartners = (f, lang) => ({
  source: "partners", lang, name: `${f.firstname} ${f.lastname}`, email: f.email, org: f.agency, message: f.context,
  payload: { site_agence: f.agency_site, equipe: f.team, pays: f.country, fonction: f.role, besoin: f.need, offre: f.offer },
});
export const fromDiagnostic = ({ toolKey, toolName, version, confidence, lang, name, email, company, indicators, evaluationId }) => ({
  source: "diagnostic", lang, name, email, org: company, message: `Diagnostic envoyé depuis le site : ${toolName}.`,
  payload: { outil: toolKey, version, confiance: confidence, indicateurs: indicators, evaluation_id: evaluationId },
});
/** `consentText` : le texte exact que la personne a vu et coché (voir consent-texts.js). Sans lui, aucun abonnement n'est créé dans l'application. */
export const fromSubscribe = ({ email, lang, consentText }) => ({
  source: "subscribe", lang, email,
  payload: consentText ? { consent_text: consentText } : undefined,
});
