#!/usr/bin/env python3
"""Génère les images de partage de l'accueil (site/assets/og-fr.png, og-en.png, 1200x630) avec l'image d'architecture du héro.
Commande : python3 tools/build_og_home.py"""
import os, glob, base64, json, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "site", "assets")
IMG = glob.glob(os.path.join(ROOT, "img", "hero-architecture-*.webp"))[0]
LOGO = ('<svg viewBox="385 213 1312 1311" fill="#fff" xmlns="http://www.w3.org/2000/svg"><path d="M385 213L670 379V1359L385 1524Z"/>'
        '<path d="M750 424L1024 581L995 606V1131L1024 1156L750 1313Z"/><path d="M1332 424L1059 581L1087 606V1131L1059 1156L1332 1313Z"/>'
        '<path d="M1697 213L1412 379V1359L1697 1524Z"/></svg>')
CARDS = {"fr": ("L'intelligence", "précède", "l'exécution.", "Abidjan · Afrique de l'Ouest", "Intelligence stratégique et créative · Beyond Transformation."),
         "en": ("Intelligence", "precedes", "execution.", "Abidjan · West Africa", "Strategic &amp; Creative Intelligence · Beyond Transformation.")}
def html(c, b64):
    a, b, d, side, sub = c
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0}}
body{{width:1200px;height:630px;position:relative;overflow:hidden;font-family:Inter,'Inter Display',Arial,sans-serif;color:#fff;background:#0A22E6 url(data:image/webp;base64,{b64}) 62% center/cover no-repeat}}
.sc{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(6,16,120,.9) 0%,rgba(6,16,120,.78) 38%,rgba(6,16,120,.2) 68%,rgba(6,16,120,0) 100%),linear-gradient(0deg,rgba(6,16,120,.6) 0%,rgba(6,16,120,0) 30%)}}
.top{{position:absolute;left:72px;right:72px;top:56px;display:flex;justify-content:space-between;align-items:center}}
.brand{{display:flex;align-items:center;gap:14px;font-weight:600;font-size:22px;letter-spacing:.2em}}.brand svg{{width:34px;height:34px}}
.side{{font-size:21px;color:#fff}}
h1{{position:absolute;left:72px;top:200px;font-size:92px;line-height:1.02;font-weight:700;letter-spacing:-.04em;text-shadow:0 2px 28px rgba(6,16,120,.5)}}
h1 em{{font-style:normal;font-weight:300;color:#DDE2FF}}
.meta{{position:absolute;left:72px;bottom:44px;font-size:21px}}
</style></head><body><div class="sc"></div><div class="top"><div class="brand">{LOGO}<span>MAIORIS</span></div><div class="side">{side}</div></div>
<h1>{a}<br><em>{b}</em><br>{d}</h1><div class="meta">{sub}</div></body></html>'''
if __name__ == "__main__":
    b64 = base64.b64encode(open(IMG, "rb").read()).decode()
    d = tempfile.mkdtemp(); spec = []
    for lang, c in CARDS.items():
        h = os.path.join(d, lang + ".html"); open(h, "w", encoding="utf-8").write(html(c, b64))
        spec.append([h, os.path.abspath(os.path.join(ROOT, f"og-{lang}.png"))])
    js = os.path.join(d, "r.js")
    open(js, "w").write("""const {chromium}=require('playwright');const s=JSON.parse(process.argv[2]);
(async()=>{const b=await chromium.launch();const p=await b.newPage({viewport:{width:1200,height:630}});
for(const [h,o] of s){await p.goto('file://'+h);await p.waitForTimeout(300);await p.screenshot({path:o});}await b.close()})();""")
    subprocess.check_call(["node", js, json.dumps(spec)])
    from PIL import Image  # palette 256 couleurs avec tramage : poids divisé par ~3, sans bande visible
    for _, o in spec:
        Image.open(o).convert("RGB").quantize(256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG).save(o, optimize=True)
    print("og-fr.png, og-en.png")
