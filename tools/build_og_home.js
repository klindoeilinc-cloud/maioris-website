// Images de partage de l'accueil (1200 x 630) : architecture du héro, titre, promesse, appel à l'action.
// Usage : node tools/build_og_home.js   (nécessite playwright ; écrit site/assets/og/home-<langue>-<empreinte>.jpg)
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path"), crypto = require("crypto");
const ROOT = path.resolve(__dirname, "..", "site");
const IMG = fs.readdirSync(path.join(ROOT, "assets/img")).find((f) => /^hero-architecture-[0-9a-f]+\.webp$/.test(f));
const SYM = '<svg viewBox="385 213 1312 1311" fill="#fff"><path d="M385 213L670 379V1359L385 1524Z"/><path d="M750 424L1024 581L995 606V1131L1024 1156L750 1313Z"/><path d="M1332 424L1059 581L1087 606V1131L1059 1156L1332 1313Z"/><path d="M1697 213L1412 379V1359L1697 1524Z"/></svg>';
const T = {
  fr: { a: "L'intelligence", b: "précède", c: "l'exécution.", sub: "Cabinet d'intelligence stratégique et créative", city: "Abidjan", q: "Lequel de vos enjeux vous freine ?", cta: "Autodiagnostic en 2 minutes" },
  en: { a: "Intelligence", b: "precedes", c: "execution.", sub: "Strategic and creative intelligence firm", city: "Abidjan", q: "Which challenge is holding you back?", cta: "Self-assessment in 2 minutes" },
};
const html = (t) => `<!doctype html><meta charset="utf-8"><style>
@font-face{font-family:G;src:url(file://${ROOT}/assets/fonts/geist-latin.woff2);font-weight:300 700}
@font-face{font-family:GM;src:url(file://${ROOT}/assets/fonts/geist-mono-latin.woff2);font-weight:500}
*{box-sizing:border-box;margin:0}body{width:1200px;height:630px;overflow:hidden;font-family:G,sans-serif;color:#fff;background:#0A22E6;position:relative}
.bg{position:absolute;inset:0;background:url(file://${ROOT}/assets/img/${IMG}) 72% center/cover no-repeat}
.sc{position:absolute;inset:0;background:linear-gradient(90deg,rgba(6,16,120,.95) 0%,rgba(6,16,120,.86) 40%,rgba(6,16,120,.34) 72%,rgba(6,16,120,0) 100%),linear-gradient(0deg,rgba(6,16,120,.55) 0%,rgba(6,16,120,0) 40%)}
.c{position:absolute;left:72px;top:58px;bottom:58px;width:760px;display:flex;flex-direction:column}
.brand{display:flex;align-items:center;gap:16px;font:500 22px GM,monospace;letter-spacing:.16em;text-transform:uppercase}
.brand svg{width:42px;height:42px}.brand span{opacity:.82}
h1{margin-top:auto;font-size:104px;line-height:.94;letter-spacing:-.055em;font-weight:700}
h1 i{font-style:normal;font-weight:300;color:#CBD2FF}
.sub{margin-top:26px;font-size:30px;line-height:1.25;color:#E6E9FF;letter-spacing:-.01em}
.row{margin-top:34px;display:flex;align-items:center;gap:22px}
.q{font-size:25px;color:#fff;opacity:.92}
.btn{display:inline-flex;align-items:center;gap:14px;background:#fff;color:#243AFF;border-radius:999px;padding:17px 30px;font-weight:600;font-size:26px;letter-spacing:-.01em;white-space:nowrap}
.btn b{font-weight:600;font-size:30px;line-height:1}
</style><div class="bg"></div><div class="sc"></div><div class="c"><div class="brand">${SYM}<span>MAIORIS · ${t.city}</span></div>
<h1>${t.a}<br><i>${t.b}</i> ${t.c}</h1><p class="sub">${t.sub}</p><div class="row"><span class="btn">${t.cta}<b>→</b></span></div></div>`;
(async () => {
  const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1200, height: 630 } });
  fs.mkdirSync(path.join(ROOT, "assets/og"), { recursive: true });
  for (const [l, t] of Object.entries(T)) {
    const tmp = `/tmp/og-home-${l}.html`; fs.writeFileSync(tmp, html(t)); await p.goto("file://" + tmp); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(400);
    const buf = await p.screenshot({ type: "jpeg", quality: 86 }); const h = crypto.createHash("sha1").update(buf).digest("hex").slice(0, 8);
    for (const f of fs.readdirSync(path.join(ROOT, "assets/og"))) if (f.startsWith(`home-${l}-`)) fs.unlinkSync(path.join(ROOT, "assets/og", f));
    const out = path.join(ROOT, "assets/og", `home-${l}-${h}.jpg`); fs.writeFileSync(out, buf); console.log(l, path.relative(ROOT, out), Math.round(buf.length / 1024) + " Ko");
  }
  await b.close();
})();
