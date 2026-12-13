const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const SITE = path.resolve(__dirname, "../site");
const FN = (p) => import(path.resolve(SITE, "functions", p));
const TOKEN = "a".repeat(64);
const ENV = { APP_ACCESS_CLIENT_ID: "id-test", APP_ACCESS_CLIENT_SECRET: "secret-test" };

function walk(dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out); else if (p.endsWith(".html")) out.push(p);
  }
  return out;
}
const decode = (s) => s.replace(/&#x27;|&#39;|&apos;/g, "'").replace(/&amp;/g, "&").replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">");
const visible = (label) => decode(label.replace(/<[^>]+>/g, "")).replace(/\s+/g, " ").trim();

test("consentement : chaque libellé affiché sur le site figure dans la liste des textes acceptés", async () => {
  const { NEWSLETTER_CONSENT_TEXTS } = await FN("_lib/consent-texts.js");
  const known = new Set([...NEWSLETTER_CONSENT_TEXTS.fr, ...NEWSLETTER_CONSENT_TEXTS.en]);
  const seen = new Set();
  let labels = 0;
  for (const file of walk(SITE)) {
    const html = fs.readFileSync(file, "utf8");
    for (const m of html.matchAll(/<label class="nl-consent[^"]*">[\s\S]*?<\/label>/g)) {
      labels++;
      const t = visible(m[0]);
      seen.add(t);
      assert.ok(known.has(t), `${path.relative(SITE, file)} : libellé absent de consent-texts.js : « ${t} »`);
    }
  }
  assert.ok(labels > 60, "les formulaires de la lettre doivent être trouvés");
  for (const t of known) assert.ok(seen.has(t), `texte accepté qui n'est plus affiché nulle part : « ${t} »`);
});

test("consentement : seul un texte identique à un libellé connu est retenu (espaces ignorés)", async () => {
  const { resolveConsentText, NEWSLETTER_CONSENT_TEXTS } = await FN("_lib/consent-texts.js");
  const fr = NEWSLETTER_CONSENT_TEXTS.fr[0];
  assert.equal(resolveConsentText("fr", fr), fr);
  assert.equal(resolveConsentText("fr", `  ${fr.replace(/ /g, "  ")}\n`), fr);
  assert.equal(resolveConsentText("en", NEWSLETTER_CONSENT_TEXTS.en[1]), NEWSLETTER_CONSENT_TEXTS.en[1]);
  assert.equal(resolveConsentText("en", fr), null, "texte français refusé pour une page anglaise");
  assert.equal(resolveConsentText("fr", fr + " Et aussi autre chose."), null);
  assert.equal(resolveConsentText("fr", "J'accepte tout."), null);
  assert.equal(resolveConsentText("fr", ""), null);
  assert.equal(resolveConsentText("fr", undefined), null);
});

test("copie vers l'app : le texte de consentement n'est transmis que s'il est connu", async () => {
  const { fromSubscribe, buildBody } = await FN("_lib/app-forward.js");
  const { NEWSLETTER_CONSENT_TEXTS } = await FN("_lib/consent-texts.js");
  const ct = NEWSLETTER_CONSENT_TEXTS.fr[1];
  const withText = buildBody(fromSubscribe({ email: "A@B.co", lang: "fr", consentText: ct }));
  assert.deepEqual(withText.payload, { consent_text: ct });
  assert.equal(withText.source, "subscribe");
  assert.equal(withText.email, "a@b.co");
  const without = buildBody(fromSubscribe({ email: "a@b.co", lang: "fr", consentText: null }));
  assert.equal("payload" in without, false, "sans texte reconnu, aucun payload : l'app ne crée pas d'abonné");
});

test("le script d'inscription envoie le libellé affiché", () => {
  const js = fs.readFileSync(path.join(SITE, "assets/newsletter.js"), "utf8");
  assert.match(js, /consent_text:/);
  assert.match(js, /\.nl-consent span/);
});

test("en-têtes : la page de désinscription n'est ni mise en cache ni indexée, le script se renouvelle", () => {
  const h = fs.readFileSync(path.join(SITE, "_headers"), "utf8");
  assert.match(h, /\/unsubscribe\n(?:  .*\n)*?  X-Robots-Tag: noindex/);
  assert.match(h, /\/assets\/newsletter\.js\n  ! Cache-Control\n  Cache-Control: public, max-age=3600/);
  assert.match(fs.readFileSync(path.join(SITE, "robots.txt"), "utf8"), /Disallow: \/unsubscribe/);
});

function mockApp(status, body) {
  const calls = [];
  const fetchImpl = async (url, init) => { calls.push({ url, init }); return { status, json: async () => body }; };
  return { calls, fetchImpl };
}
const req = (method, url, { body, type = "application/x-www-form-urlencoded" } = {}) =>
  new Request(url, { method, headers: body ? { "content-type": type } : {}, body });

test("désinscription : un GET n'agit jamais, il demande confirmation", async () => {
  const { handle } = await FN("unsubscribe.js");
  const app = mockApp(200, { status: "unsubscribed" });
  const r = await handle(req("GET", `https://maioris.net/unsubscribe?t=${TOKEN}`), ENV, app.fetchImpl);
  assert.equal(r.status, 200);
  const html = await r.text();
  assert.match(html, /Me désinscrire/);
  assert.match(html, /Unsubscribe me/);
  assert.equal(app.calls.length, 0, "un robot qui ouvre le lien ne désinscrit personne");
  assert.equal(r.headers.get("cache-control"), "no-store");
  assert.match(r.headers.get("x-robots-tag"), /noindex/);
  assert.equal(r.headers.get("referrer-policy"), "no-referrer");
});

test("désinscription : jeton absent ou mal formé = page « lien invalide », sans appel à l'app", async () => {
  const { handle } = await FN("unsubscribe.js");
  const app = mockApp(200, { status: "unsubscribed" });
  for (const url of ["https://maioris.net/unsubscribe", "https://maioris.net/unsubscribe?t=court", `https://maioris.net/unsubscribe?t=${"z".repeat(64)}`, `https://maioris.net/unsubscribe?t=${TOKEN}<script>`]) {
    const r = await handle(req("GET", url), ENV, app.fetchImpl);
    assert.equal(r.status, 404, url);
    assert.doesNotMatch(await r.text(), /<script>/);
  }
  const p = await handle(req("POST", "https://maioris.net/unsubscribe?t=court", { body: "confirm=1" }), ENV, app.fetchImpl);
  assert.equal(p.status, 404);
  assert.equal(app.calls.length, 0);
});

test("désinscription : un POST sans confirmation ni demande en un clic ne fait rien", async () => {
  const { handle } = await FN("unsubscribe.js");
  const app = mockApp(200, { status: "unsubscribed" });
  const r = await handle(req("POST", `https://maioris.net/unsubscribe?t=${TOKEN}`, { body: "autre=1" }), ENV, app.fetchImpl);
  assert.match(await r.text(), /Me désinscrire/);
  assert.equal(app.calls.length, 0);
});

test("désinscription : confirmation = appel à l'app avec le jeton de service, puis page de confirmation", async () => {
  const { handle } = await FN("unsubscribe.js");
  for (const status of ["unsubscribed", "already"]) {
    const app = mockApp(200, { status });
    const r = await handle(req("POST", `https://maioris.net/unsubscribe?t=${TOKEN}`, { body: "confirm=1" }), ENV, app.fetchImpl);
    assert.equal(r.status, 200);
    assert.match(await r.text(), /désinscrit/);
    assert.equal(app.calls.length, 1);
    assert.equal(app.calls[0].url, "https://app.maioris.net/api/unsubscribe");
    assert.equal(app.calls[0].init.headers["CF-Access-Client-Id"], "id-test");
    assert.equal(app.calls[0].init.headers["CF-Access-Client-Secret"], "secret-test");
    assert.deepEqual(JSON.parse(app.calls[0].init.body), { token: TOKEN });
  }
});

test("désinscription en un clic depuis le client de messagerie : 200 sans page", async () => {
  const { handle } = await FN("unsubscribe.js");
  const app = mockApp(200, { status: "unsubscribed" });
  const r = await handle(req("POST", `https://maioris.net/unsubscribe?t=${TOKEN}`, { body: "List-Unsubscribe=One-Click" }), ENV, app.fetchImpl);
  assert.equal(r.status, 200);
  assert.equal(await r.text(), "OK");
  assert.equal(app.calls.length, 1);
  const bad = await handle(req("POST", "https://maioris.net/unsubscribe?t=court", { body: "List-Unsubscribe=One-Click" }), ENV, app.fetchImpl);
  assert.equal(bad.status, 400);
});

test("désinscription : jeton inconnu de l'app = lien invalide ; panne ou configuration absente = nouvel essai proposé", async () => {
  const { handle } = await FN("unsubscribe.js");
  const url = `https://maioris.net/unsubscribe?t=${TOKEN}`;
  const unknown = mockApp(200, { status: "unknown" });
  assert.equal((await handle(req("POST", url, { body: "confirm=1" }), ENV, unknown.fetchImpl)).status, 404);
  const down = mockApp(502, {});
  const rd = await handle(req("POST", url, { body: "confirm=1" }), ENV, down.fetchImpl);
  assert.equal(rd.status, 503);
  assert.match(await rd.text(), /Me désinscrire/, "le bouton reste disponible");
  assert.equal(down.calls.length, 2, "un second essai sur une erreur serveur");
  const refused = mockApp(403, {});
  assert.equal((await handle(req("POST", url, { body: "confirm=1" }), ENV, refused.fetchImpl)).status, 503);
  assert.equal(refused.calls.length, 1, "un refus définitif n'est pas rejoué");
  const noCfg = mockApp(200, { status: "unsubscribed" });
  assert.equal((await handle(req("POST", url, { body: "confirm=1" }), {}, noCfg.fetchImpl)).status, 503);
  assert.equal(noCfg.calls.length, 0);
  const oneClick = await handle(req("POST", url, { body: "List-Unsubscribe=One-Click" }), {}, noCfg.fetchImpl);
  assert.equal(oneClick.status, 503);
});

test("désinscription : réseau en panne, aucune exception et jamais le jeton dans les journaux", async () => {
  const { handle } = await FN("unsubscribe.js");
  const logs = [];
  const orig = { error: console.error, log: console.log, warn: console.warn };
  console.error = console.log = console.warn = (...a) => logs.push(a.join(" "));
  try {
    const r = await handle(req("POST", `https://maioris.net/unsubscribe?t=${TOKEN}`, { body: "confirm=1" }), ENV, async () => { throw new Error("réseau"); });
    assert.equal(r.status, 503);
  } finally { Object.assign(console, orig); }
  assert.equal(logs.some((l) => l.includes(TOKEN)), false);
});

test("désinscription : méthodes non prévues refusées", async () => {
  const { handle } = await FN("unsubscribe.js");
  const r = await handle(req("PUT", `https://maioris.net/unsubscribe?t=${TOKEN}`), ENV, mockApp(200, {}).fetchImpl);
  assert.equal(r.status, 405);
});
