const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");

const FN = (p) => import(path.resolve(__dirname, "../site/functions", p));
const ENV = { APP_ACCESS_CLIENT_ID: "id-test", APP_ACCESS_CLIENT_SECRET: "secret-test" };
const reply = (status) => ({ status, ok: status < 400 });

test("copie vers l'app : sans secrets, rien n'est envoyé et rien ne casse", async () => {
  const { sendToApp } = await FN("_lib/app-forward.js");
  let calls = 0;
  const r = await sendToApp({}, { source: "contact", email: "a@b.co" }, async () => { calls++; return reply(201); });
  assert.deepEqual(r, { sent: false, reason: "config" });
  assert.equal(calls, 0);
});

test("copie vers l'app : en-têtes du jeton, corps en liste blanche, e-mail en minuscules", async () => {
  const { sendToApp } = await FN("_lib/app-forward.js");
  let seen;
  const r = await sendToApp(ENV, { source: "contact", lang: "en", name: " Ada ", email: "ADA@Example.COM", org: "Studio", message: "Bonjour", payload: { pays: "CI", vide: "" } },
    async (url, init) => { seen = { url, init }; return reply(201); });
  assert.equal(r.sent, true);
  assert.equal(seen.url, "https://app.maioris.net/api/ingest");
  assert.equal(seen.init.headers["CF-Access-Client-Id"], "id-test");
  assert.equal(seen.init.headers["CF-Access-Client-Secret"], "secret-test");
  const b = JSON.parse(seen.init.body);
  assert.deepEqual(Object.keys(b).sort(), ["email", "external_id", "lang", "message", "name", "org", "payload", "source"]);
  assert.equal(b.email, "ada@example.com");
  assert.equal(b.name, "Ada");
  assert.equal(b.lang, "en");
  assert.deepEqual(b.payload, { pays: "CI" });
  assert.match(b.external_id, /^[0-9a-f-]{36}$/);
});

test("copie vers l'app : nouvel essai sur erreur serveur avec le MÊME identifiant, puis succès", async () => {
  const { sendToApp } = await FN("_lib/app-forward.js");
  const ids = [], codes = [503, 500, 201];
  const r = await sendToApp(ENV, { source: "subscribe", email: "a@b.co" }, async (_u, init) => { ids.push(JSON.parse(init.body).external_id); return reply(codes.shift()); });
  assert.equal(r.sent, true);
  assert.equal(ids.length, 3);
  assert.equal(new Set(ids).size, 1);
});

test("copie vers l'app : le doublon (200) compte comme un succès", async () => {
  const { sendToApp } = await FN("_lib/app-forward.js");
  assert.equal((await sendToApp(ENV, { source: "contact", email: "a@b.co" }, async () => reply(200))).sent, true);
});

test("copie vers l'app : un refus 4xx n'est pas réessayé", async () => {
  const { sendToApp } = await FN("_lib/app-forward.js");
  let calls = 0;
  const r = await sendToApp(ENV, { source: "contact", email: "a@b.co" }, async () => { calls++; return reply(403); });
  assert.equal(r.sent, false); assert.equal(r.status, 403); assert.equal(calls, 1);
});

test("copie vers l'app : une panne réseau ne lève jamais d'erreur", async () => {
  const { sendToApp } = await FN("_lib/app-forward.js");
  const r = await sendToApp(ENV, { source: "contact", email: "a@b.co" }, async () => { throw new Error("réseau"); });
  assert.equal(r.sent, false);
});

test("copie vers l'app : charge utile trop grosse remplacée, jamais envoyée au-delà de la limite", async () => {
  const { buildBody } = await FN("_lib/app-forward.js");
  const b = buildBody({ source: "diagnostic", email: "a@b.co", payload: { a: "x".repeat(900), b: "x".repeat(900), c: "x".repeat(900), d: "x".repeat(900), e: "x".repeat(900), f: "x".repeat(900), g: "x".repeat(900), h: "x".repeat(900) } });
  assert.ok(JSON.stringify(b.payload).length <= 8000);
});

test("copie vers l'app : correspondances des quatre formulaires", async () => {
  const m = await FN("_lib/app-forward.js");
  const c = m.buildBody(m.fromContact({ name: "N", email: "n@x.co", organisation: "O", context: "Ctx", lang: "fr", role: "dir", sector: "s", country: "CI", challenges: "e", support: "sup", budget: "b", phone: "1" }));
  assert.equal(c.source, "contact"); assert.equal(c.org, "O"); assert.equal(c.payload.accompagnement, "sup");
  const p = m.buildBody(m.fromPartners({ firstname: "A", lastname: "B", email: "p@x.co", agency: "Ag", context: "Ctx", agency_site: "ag.co", team: "t", country: "CI", role: "r", need: "n", offer: "o" }, "en"));
  assert.equal(p.source, "partners"); assert.equal(p.name, "A B"); assert.equal(p.lang, "en");
  const d = m.buildBody(m.fromDiagnostic({ toolKey: "coi", toolName: "Snapshot", version: "1", confidence: "high", lang: "fr", name: "N", email: "n@x.co", company: "O", indicators: { A: 3 }, evaluationId: "ev1" }));
  assert.equal(d.source, "diagnostic"); assert.equal(d.payload.evaluation_id, "ev1"); assert.equal(d.payload.outil, "coi");
  const s = m.buildBody(m.fromSubscribe({ email: "S@x.co", lang: "fr" }));
  assert.deepEqual(Object.keys(s).sort(), ["email", "external_id", "lang", "source"]);
});

test("formulaires : la copie est planifiée sans bloquer la réponse, et le formulaire répond comme avant", async () => {
  const { onRequestPost } = await FN("api/contact.js");
  const calls = []; const real = global.fetch;
  global.fetch = async (url, init) => { calls.push(String(url)); return { ok: true, status: url.includes("app.maioris.net") ? 201 : 200, json: async () => ({}) }; };
  try {
    const wait = [];
    const body = { organisation: "Org", name: "Ada", email: "ada@example.com", context: "x".repeat(60), support: "diagnostic", consent: true, lang: "fr" };
    const res = await onRequestPost({ request: new Request("https://maioris.net/api/contact", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) }),
      env: { RESEND_API_KEY: "k", CONTACT_TO: "t@x.co", CONTACT_FROM: "M <s@x.co>", ...ENV }, waitUntil: (p) => wait.push(p) });
    assert.equal(res.status, 200);
    assert.equal(wait.length, 1);
    await Promise.all(wait);
    assert.ok(calls.some((u) => u.includes("app.maioris.net/api/ingest")));
  } finally { global.fetch = real; }
});

test("formulaires : sans secrets, le formulaire de contact fonctionne comme avant", async () => {
  const { onRequestPost } = await FN("api/contact.js");
  const calls = []; const real = global.fetch;
  global.fetch = async (url) => { calls.push(String(url)); return { ok: true, status: 200, json: async () => ({}) }; };
  try {
    const body = { organisation: "Org", name: "Ada", email: "ada@example.com", context: "x".repeat(60), support: "diagnostic", consent: true, lang: "fr" };
    const res = await onRequestPost({ request: new Request("https://maioris.net/api/contact", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) }),
      env: { RESEND_API_KEY: "k", CONTACT_TO: "t@x.co", CONTACT_FROM: "M <s@x.co>" }, waitUntil: () => {} });
    assert.equal(res.status, 200);
    assert.ok(!calls.some((u) => u.includes("app.maioris.net")));
  } finally { global.fetch = real; }
});
