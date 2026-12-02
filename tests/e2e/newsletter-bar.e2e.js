// Barre d'inscription à la lettre : validation, envoi réel de la requête, messages de succès, de limite et d'échec, accessibilité.
const { chromium, devices } = require("playwright");
const fs = require("fs");
const { start } = require("../helpers/pages-dev.js");
const AXE = process.env.AXE ? fs.readFileSync(process.env.AXE, "utf8") : null;
let fails = 0; const ok = (c, m) => { if (!c) { fails++; console.log("  ECHEC", m); } else console.log("  ok   ", m); };
(async () => {
  const s = await start({ mail: false }); const b = await chromium.launch();
  for (const [lang, prof, url] of [["fr", "desktop", "/fr/index.html"], ["en", "desktop", "/en/advisory/claas.html"], ["fr", "mobile", "/fr/a-propos.html"]]) {
    console.log(`\n== ${lang} ${prof} ${url}`);
    const ctx = await b.newContext(prof === "mobile" ? { ...devices["iPhone 13"], reducedMotion: "reduce" } : { viewport: { width: 1366, height: 900 }, reducedMotion: "reduce" }), page = await ctx.newPage(), problems = [], bodies = [];
    page.on("console", (m) => { if (["error", "warning"].includes(m.type()) && !/status of (4\d\d|5\d\d)/.test(m.text())) problems.push(m.text()); }); page.on("pageerror", (e) => problems.push(String(e)));
    await page.route("**/plausible.io/**", (r) => r.fulfill({ status: 200, contentType: "application/javascript", body: "" }));
    let mode = "ok";
    await page.route("**/api/subscribe", (r) => { bodies.push(JSON.parse(r.request().postData())); return mode === "ok" ? r.fulfill({ status: 200, contentType: "application/json", body: '{"ok":true}' }) : mode === "rate" ? r.fulfill({ status: 429, contentType: "application/json", body: '{"ok":false,"error":"rate"}' }) : r.fulfill({ status: 502, contentType: "application/json", body: '{"ok":false,"error":"subscribe"}' }); });
    await page.goto(s.base + url); const bar = page.locator(".nlb"); await bar.scrollIntoViewIfNeeded();
    const T = lang === "fr" ? { need: "Saisissez une adresse e-mail valide", ok: "Merci, vous êtes inscrit(e)", err: "L'inscription n'a pas abouti", rate: "Trop de tentatives" } : { need: "Enter a valid email address", ok: "Thank you, you are subscribed", err: "could not be completed", rate: "Too many attempts" };
    ok(await bar.count() === 1 && await page.locator(".nlb input[name=consent]").isChecked() === false, "barre présente, consentement non pré-coché");
    ok(await page.locator(".nlb .nl-hp").evaluate((e) => e.getBoundingClientRect().width <= 2 && e.getBoundingClientRect().left < -1000), "piège anti-robot hors écran");
    await page.click(".nlb button[type=submit]"); await page.waitForTimeout(200);
    ok((await page.textContent(".nlb .nl-status")).includes(T.need) && await page.locator("#nl-email").getAttribute("aria-invalid") === "true", "adresse vide : message et champ signalé");
    await page.fill("#nl-email", "pas-un-email"); await page.check(".nlb input[name=consent]", { force: true }); await page.click(".nlb button[type=submit]"); await page.waitForTimeout(200);
    ok(bodies.length === 0 && (await page.textContent(".nlb .nl-status")).includes(T.need), "adresse invalide : aucune requête envoyée");
    await page.fill("#nl-email", "awa@example.com"); await page.uncheck(".nlb input[name=consent]", { force: true }); await page.click(".nlb button[type=submit]"); await page.waitForTimeout(200);
    ok(bodies.length === 0 && await page.locator(".nlb input[name=consent]").getAttribute("aria-invalid") === "true", "sans consentement : aucune requête envoyée");
    await page.check(".nlb input[name=consent]", { force: true }); await page.click(".nlb button[type=submit]"); await page.waitForSelector(".nlb .nl-status.ok");
    ok(bodies.length === 1 && bodies[0].email === "awa@example.com" && bodies[0].consent === true && bodies[0].lang === lang && bodies[0].website === "", "requête envoyée avec adresse, consentement, langue, piège vide");
    ok((await page.textContent(".nlb .nl-status")).includes(T.ok) && await page.inputValue("#nl-email") === "", "succès affiché, formulaire vidé");
    ok(await page.locator(".nlb button[type=submit]").isDisabled(), "après un succès, le bouton reste inactif (pas de double envoi)");
    await page.reload(); await page.locator(".nlb").scrollIntoViewIfNeeded();
    mode = "rate"; await page.fill("#nl-email", "awa@example.com"); await page.check(".nlb input[name=consent]", { force: true }); await page.click(".nlb button[type=submit]"); await page.waitForSelector(".nlb .nl-status.err");
    ok((await page.textContent(".nlb .nl-status")).includes(T.rate), "limite atteinte : message dédié");
    mode = "fail"; await page.click(".nlb button[type=submit]"); await page.waitForFunction((t) => document.querySelector(".nlb .nl-status").textContent.includes(t), T.err);
    ok(!(await page.textContent(".nlb .nl-status")).includes(T.ok) && await page.locator(".nlb button[type=submit]").isEnabled(), "échec : jamais de faux succès, bouton réactivé");
    ok((await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)) <= 0, "aucun défilement horizontal");
    if (AXE) { await page.addScriptTag({ content: AXE }); const r = await page.evaluate(() => axe.run({ runOnly: ["wcag2a", "wcag2aa", "wcag21aa"] })); ok(r.violations.length === 0, "axe : " + r.violations.map((v) => v.id + "(" + v.nodes.length + ")").join(",")); }
    ok(problems.length === 0, "aucune erreur console : " + problems.join(" | ").slice(0, 160));
    if (lang === "fr" && prof === "desktop") await bar.screenshot({ path: "/tmp/nlbar.png" });
    await ctx.close();
  }
  await b.close(); await s.close();
  console.log(fails ? `\n${fails} ECHEC(S)` : "\nTOUT PASSE"); process.exit(fails ? 1 : 0);
})();
