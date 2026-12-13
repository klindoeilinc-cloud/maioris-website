/**
 * MAIORIS.NET : désinscription de la lettre (Cloudflare Pages Function).
 *   GET  /unsubscribe?t=<jeton>   affiche une page de confirmation (aucune action : un robot qui ouvre le lien ne désinscrit personne)
 *   POST /unsubscribe?t=<jeton>   désinscrit : bouton de la page (champ confirm) ou un clic depuis le client de messagerie (List-Unsubscribe=One-Click)
 *
 * La désinscription est faite dans l'application MAIORIS (POST /api/unsubscribe) avec le jeton de service Cloudflare Access.
 * Secrets à définir dans Cloudflare Pages : APP_ACCESS_CLIENT_ID, APP_ACCESS_CLIENT_SECRET (les mêmes que pour la copie des formulaires).
 * Optionnel : APP_UNSUBSCRIBE_URL (par défaut https://app.maioris.net/api/unsubscribe).
 *
 * Le jeton n'est jamais journalisé. La page est en no-store, noindex et sans référent.
 */
const DEFAULT_URL = "https://app.maioris.net/api/unsubscribe";
const TOKEN_RE = /^[0-9a-f]{64}$/;
const TIMEOUT_MS = 8000;

const T = {
  confirm: { code: 200, fr: ["Vous désinscrire de la lettre", "Confirmez pour ne plus recevoir la lettre MAIORIS Insights à cette adresse."], en: ["Unsubscribe from the newsletter", "Confirm to stop receiving the MAIORIS Insights newsletter at this address."] },
  done: { code: 200, fr: ["Vous êtes désinscrit(e)", "Vous ne recevrez plus la lettre MAIORIS Insights. Vous pouvez vous réinscrire à tout moment depuis le site."], en: ["You are unsubscribed", "You will no longer receive the MAIORIS Insights newsletter. You can subscribe again at any time from the website."] },
  invalid: { code: 404, fr: ["Lien invalide", "Ce lien de désinscription n'est pas valide ou a expiré. Écrivez à hello@maioris.net et nous le ferons pour vous."], en: ["Invalid link", "This unsubscribe link is not valid or has expired. Write to hello@maioris.net and we will do it for you."] },
  retry: { code: 503, fr: ["Réessayez dans un instant", "La désinscription n'a pas pu être enregistrée. Réessayez, ou écrivez à hello@maioris.net."], en: ["Please try again", "Your request could not be saved. Try again, or write to hello@maioris.net."] },
};

const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
const HEADERS = {
  "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "X-Robots-Tag": "noindex, nofollow", "Referrer-Policy": "no-referrer",
};

/** Page bilingue (français puis anglais) : le jeton ne porte pas la langue de la personne. */
export function renderPage(state, token) {
  const s = T[state];
  const block = (l) => `<section lang="${l}"><h1>${esc(s[l][0])}</h1><p>${esc(s[l][1])}</p>${
    state === "confirm" || state === "retry"
      ? `<form method="post" action="/unsubscribe?t=${esc(token)}"><input type="hidden" name="confirm" value="1"><button type="submit">${l === "fr" ? "Me désinscrire" : "Unsubscribe me"}</button></form>` : ""}</section>`;
  const html = `<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>MAIORIS</title>
<style>body{font-family:system-ui,-apple-system,Segoe UI,sans-serif;margin:0;background:#fff;color:#0b1437;display:grid;place-items:center;min-height:100vh;padding:24px}main{max-width:34rem;width:100%}h1{font-size:1.4rem;margin:0 0 .5rem}p{line-height:1.55;color:#374151;margin:0 0 1rem}section+section{margin-top:2rem;padding-top:2rem;border-top:1px solid #e5e7eb}button{background:#1d2bff;color:#fff;border:0;border-radius:10px;padding:.7rem 1.2rem;font-size:1rem;cursor:pointer}.brand{font-weight:700;letter-spacing:.2em;font-size:.8rem;margin-bottom:1.5rem}</style></head>
<body><main><div class="brand">MAIORIS</div>${block("fr")}${block("en")}</main></body></html>`;
  return new Response(html, { status: s.code, headers: HEADERS });
}

/** Appelle l'application. Renvoie "unsubscribed" | "already" | "unknown" | "error". Ne lève jamais d'erreur. */
export async function callApp(env, token, fetchImpl = fetch) {
  if (!env || !env.APP_ACCESS_CLIENT_ID || !env.APP_ACCESS_CLIENT_SECRET) return "error";
  for (let i = 0; i < 2; i++) {
    try {
      const r = await fetchImpl(env.APP_UNSUBSCRIBE_URL || DEFAULT_URL, {
        method: "POST",
        headers: { "content-type": "application/json", "CF-Access-Client-Id": env.APP_ACCESS_CLIENT_ID, "CF-Access-Client-Secret": env.APP_ACCESS_CLIENT_SECRET },
        body: JSON.stringify({ token }),
        signal: AbortSignal.timeout(TIMEOUT_MS),
      });
      if (r.status === 200) {
        const j = await r.json().catch(() => ({}));
        return ["unsubscribed", "already", "unknown"].includes(j.status) ? j.status : "error";
      }
      if (r.status < 500) return "error"; // refus définitif (jeton de service, format) : inutile de réessayer
    } catch { /* réseau : un second essai */ }
  }
  return "error";
}

export async function handle(request, env, fetchImpl = fetch) {
  const url = new URL(request.url);
  const token = (url.searchParams.get("t") || "").trim().toLowerCase();

  if (request.method === "GET" || request.method === "HEAD") {
    return TOKEN_RE.test(token) ? renderPage("confirm", token) : renderPage("invalid", "");
  }
  if (request.method !== "POST") return new Response("Method Not Allowed", { status: 405, headers: { Allow: "GET, HEAD, POST", "Cache-Control": "no-store" } });

  let form = new URLSearchParams();
  try {
    const type = (request.headers.get("content-type") || "").toLowerCase();
    if (type.includes("application/x-www-form-urlencoded")) form = new URLSearchParams((await request.text()).slice(0, 2000));
  } catch { /* corps illisible : traité comme vide */ }
  const oneClick = form.get("List-Unsubscribe") === "One-Click";
  const confirmed = form.get("confirm") === "1";
  const tok = TOKEN_RE.test(token) ? token : (form.get("t") || "").trim().toLowerCase();
  if (!TOKEN_RE.test(tok)) return oneClick ? new Response("Invalid", { status: 400, headers: { "Cache-Control": "no-store" } }) : renderPage("invalid", "");
  // Sans clic de confirmation ni demande en un clic du client de messagerie, on ne fait rien.
  if (!oneClick && !confirmed) return renderPage("confirm", tok);

  const result = await callApp(env, tok, fetchImpl);
  if (oneClick) return new Response(result === "error" ? "Unavailable" : "OK", { status: result === "error" ? 503 : 200, headers: { "Cache-Control": "no-store" } });
  if (result === "unsubscribed" || result === "already") return renderPage("done", tok);
  if (result === "unknown") return renderPage("invalid", "");
  return renderPage("retry", tok);
}

export const onRequest = ({ request, env }) => handle(request, env);
