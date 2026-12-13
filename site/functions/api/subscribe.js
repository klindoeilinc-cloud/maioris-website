/**
 * MAIORIS.NET : inscription à la lettre MAIORIS Insights (Cloudflare Pages Function).
 * POST /api/subscribe  →  ajoute l'adresse à une audience Resend, puis envoie un e-mail de bienvenue.
 *
 * Variables d'environnement à définir dans Cloudflare Pages :
 *   RESEND_API_KEY        clé API Resend (déjà utilisée par le formulaire de contact)
 *   RESEND_API_KEY_SITE   (facultatif) seconde clé, essayée pour les contacts si la première est refusée (par exemple clé « envoi seul »)
 *   RESEND_AUDIENCE_ID    identifiant de l'audience Resend qui reçoit les inscriptions
 *   CONTACT_FROM          expéditeur vérifié dans Resend (déjà utilisé par le formulaire de contact)
 * Optionnel :
 *   RESEND_AUDIENCE_ID_EN audience distincte pour les inscriptions faites depuis les pages en anglais
 *   CONTACT_TO            adresse en réponse aux e-mails de bienvenue (ex. hello@maioris.net)
 *   RATE_KV               espace KV lié, pour limiter à 5 inscriptions par heure et par adresse IP
 *
 * Aucune réponse ne prétend qu'une inscription a réussi sans que Resend l'ait acceptée.
 */
import { pdfAttachment, pdfName } from "../_lib/pdf.js";
import { forwardToApp, fromSubscribe } from "../_lib/app-forward.js";
import { resolveConsentText } from "../_lib/consent-texts.js";

const ALLOWED_ORIGINS = ["https://maioris.net", "https://www.maioris.net"];

const json = (body, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" } });

const clean = (v, max) => String(v ?? "").replace(/[\u0000-\u001f\u007f]/g, " ").trim().slice(0, max);

const WELCOME = {
  fr: {
    subject: "Bienvenue dans MAIORIS Insights",
    html: "<p>Bonjour,</p><p>Votre inscription à la lettre <b>MAIORIS Insights</b> est bien enregistrée. Vous recevrez une analyse par mois sur la direction créative stratégique, la performance créative et les marchés africains.</p><p>Pour vous désinscrire à tout moment, répondez simplement à ce message en écrivant « désinscription », ou utilisez le lien présent dans chaque lettre.</p><p>MAIORIS Group<br>Abidjan, Côte d'Ivoire</p>",
    text: "Bonjour,\n\nVotre inscription à la lettre MAIORIS Insights est bien enregistrée. Vous recevrez une analyse par mois sur la direction créative stratégique, la performance créative et les marchés africains.\n\nPour vous désinscrire à tout moment, répondez à ce message en écrivant « désinscription », ou utilisez le lien présent dans chaque lettre.\n\nMAIORIS Group\nAbidjan, Côte d'Ivoire",
  },
  en: {
    subject: "Welcome to MAIORIS Insights",
    html: "<p>Hello,</p><p>Your subscription to the <b>MAIORIS Insights</b> newsletter is confirmed. You will receive one analysis a month on strategic creative direction, creative performance and African markets.</p><p>To unsubscribe at any time, simply reply to this message with “unsubscribe”, or use the link in every issue.</p><p>MAIORIS Group<br>Abidjan, Côte d'Ivoire</p>",
    text: "Hello,\n\nYour subscription to the MAIORIS Insights newsletter is confirmed. You will receive one analysis a month on strategic creative direction, creative performance and African markets.\n\nTo unsubscribe at any time, reply to this message with \"unsubscribe\", or use the link in every issue.\n\nMAIORIS Group\nAbidjan, Côte d'Ivoire",
  },
};

export async function onRequestPost({ request, env, waitUntil }) {
  const origin = request.headers.get("Origin");
  if (origin && !ALLOWED_ORIGINS.includes(origin) && !origin.endsWith(".pages.dev")) return json({ ok: false, error: "origin" }, 403);

  let data;
  try { data = await request.json(); } catch { return json({ ok: false, error: "format" }, 400); }

  // champ piège : un humain ne le remplit jamais
  if (data.website) return json({ ok: true });

  const email = clean(data.email, 200).toLowerCase();
  const lang = data.lang === "en" ? "en" : "fr";
  const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email);
  if (!emailOk || data.consent !== true) return json({ ok: false, error: "validation" }, 422);

  if (env.RATE_KV) {
    const ip = request.headers.get("CF-Connecting-IP") || "unknown";
    const key = "sub:" + ip;
    const n = parseInt((await env.RATE_KV.get(key)) || "0", 10);
    if (n >= 5) return json({ ok: false, error: "rate" }, 429);
    await env.RATE_KV.put(key, String(n + 1), { expirationTtl: 3600 });
  }

  const audience = (lang === "en" && env.RESEND_AUDIENCE_ID_EN) || env.RESEND_AUDIENCE_ID;
  if (!env.RESEND_API_KEY || !audience || !env.CONTACT_FROM) {
    console.error("subscribe: configuration incomplète, variables manquantes :", [!env.RESEND_API_KEY && "RESEND_API_KEY", !audience && (lang === "en" ? "RESEND_AUDIENCE_ID ou RESEND_AUDIENCE_ID_EN" : "RESEND_AUDIENCE_ID"), !env.CONTACT_FROM && "CONTACT_FROM"].filter(Boolean).join(", "));
    return json({ ok: false, error: "config" }, 500);
  }

  const headers = { Authorization: `Bearer ${env.RESEND_API_KEY}`, "Content-Type": "application/json" };

  // API actuelle de Resend : POST /contacts avec le segment (l'ancien identifiant d'audience reste valable comme identifiant de segment).
  // Si elle refuse la demande, repli sur l'ancien appel /audiences/{id}/contacts. Aucun succès n'est annoncé sans acceptation par Resend.
  // Un contact déjà présent (409) est un succès pour le visiteur ; tout autre refus est journalisé (statut et message de Resend, sans clé ni adresse).
  // Deux clés possibles : RESEND_API_KEY, puis RESEND_API_KEY_SITE si elle existe. Une clé « envoi seul » ne peut pas gérer les contacts : la seconde est alors essayée.
  const attempt = async (key, label, url, body) => {
    try {
      const r = await fetch(url, { method: "POST", headers: { ...headers, Authorization: `Bearer ${key}` }, body: JSON.stringify(body) });
      if (r.ok || r.status === 409) return true;
      let msg = ""; try { const j = await r.json(); msg = String(j.message || j.name || "").slice(0, 160); } catch { /* corps vide */ }
      console.error("subscribe: refus de Resend", label, r.status, msg);
    } catch (e) { console.error("subscribe: échec réseau vers Resend", label, e && e.message); }
    return false;
  };
  const keys = [["clé principale", env.RESEND_API_KEY], ["clé site", env.RESEND_API_KEY_SITE]].filter((k, i, a) => k[1] && a.findIndex((x) => x[1] === k[1]) === i);
  let accepted = false;
  for (const [name, key] of keys) {
    accepted = (await attempt(key, name + " contacts", "https://api.resend.com/contacts", { email, unsubscribed: false, segments: [{ id: audience }] }))
      || (await attempt(key, name + " audiences", `https://api.resend.com/audiences/${encodeURIComponent(audience)}/contacts`, { email, unsubscribed: false }));
    if (accepted) break;
  }
  if (!accepted) return json({ ok: false, error: "subscribe" }, 502);

  // e-mail de bienvenue : un échec d'envoi n'annule pas l'inscription
  try {
    const w = WELCOME[lang];
    await fetch("https://api.resend.com/emails", {
      method: "POST", headers,
      body: JSON.stringify({ from: env.CONTACT_FROM, to: [email], reply_to: env.CONTACT_TO || undefined, subject: w.subject, html: w.html, text: w.text }),
    });
  } catch { /* ignoré */ }

  // notification à l'équipe avec un PDF de l'inscription (si CONTACT_TO est défini) ; sans effet sur la réponse
  if (env.CONTACT_TO) {
    try {
      const att = pdfAttachment({
        lang: "fr", kicker: "Lettre MAIORIS Insights", title: "Nouvelle inscription à la lettre", subtitle: "Adresse saisie par le visiteur sur maioris.net.", ref: "INS-" + [...crypto.getRandomValues(new Uint8Array(3))].map((b) => b.toString(16).padStart(2, "0")).join("").toUpperCase(),
        blocks: [{ h: "Inscription", rows: [["E-mail", email], ["Langue de la page", lang]] }, { note: "Le visiteur a coché le consentement avant de s'inscrire. L'adresse a été ajoutée à l'audience Resend et un e-mail de bienvenue lui a été envoyé." }],
      }, pdfName("inscription", email.split("@")[0]));
      await fetch("https://api.resend.com/emails", {
        method: "POST", headers,
        body: JSON.stringify({ from: env.CONTACT_FROM, to: [env.CONTACT_TO], subject: `${att ? "" : "[PDF non généré] "}[MAIORIS] Inscription lettre | ${email}`, text: `Nouvelle inscription à la lettre MAIORIS Insights : ${email} (${lang}).` + (att ? " Détail en pièce jointe." : " Le PDF n'a pas pu être généré."), ...(att ? { attachments: att } : {}) }),
      });
    } catch { /* ignoré */ }
  }
  // Copie vers le back-office : jamais bloquante. Le texte de consentement n'est transmis que s'il est identique à un libellé connu.
  forwardToApp({ env, waitUntil }, fromSubscribe({ email, lang, consentText: resolveConsentText(lang, data.consent_text) }));
  return json({ ok: true });
}
