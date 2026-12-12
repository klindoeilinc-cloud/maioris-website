#!/usr/bin/env python3
"""Photos en WebP responsives (800 et 1600 px, srcset + sizes), idempotent.
Sources : tools/source/photos/<nom>.jpg. Sorties : site/assets/photos/<nom>-<empreinte>-<largeur>.webp.
Toute balise <img src=".../assets/photos/<nom>.jpg"> des pages est réécrite ; relancée sans effet si déjà faite.
Commande : python3 tools/build_photos.py   (appelée par finalize.py)"""
import glob, hashlib, os, re
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "source", "photos")
SITE = os.path.join(HERE, "..", "site")
OUT = os.path.join(SITE, "assets", "photos")
WIDTHS = (800, 1600)
SIZES_WIDE = "(min-width: 1200px) 1190px, 100vw"
SIZES_PORTRAIT = "(min-width: 761px) 440px, calc(100vw - 40px)"
IMG = re.compile(r'<img\b[^>]*?src="((?:\.\./)*assets/photos/([a-z0-9\-]+)\.jpg)"[^>]*>')

def build(name):
    p = os.path.join(SRC, name + ".jpg")
    raw = open(p, "rb").read(); h = hashlib.sha1(raw).hexdigest()[:8]
    im = Image.open(p).convert("RGB"); files = []
    for w in WIDTHS:
        if im.width < w and files: continue
        t = im if im.width <= w else im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
        f = f"{name}-{h}-{min(w, im.width)}.webp"; dst = os.path.join(OUT, f)
        if not os.path.exists(dst): t.save(dst, "WEBP", quality=80, method=6)
        files.append((f, t.width))
    return files, im.size

def convert(s, cache):
    def rep(m):
        tag, src, name = m.group(0), m.group(1), m.group(2)
        if not os.path.exists(os.path.join(SRC, name + ".jpg")): return tag
        if name not in cache: cache[name] = build(name)
        files, (W, H) = cache[name]
        pre = src[: src.index("assets/photos/")] + "assets/photos/"
        portrait = "portrait" in s[max(0, m.start() - 260): m.start()]
        srcset = ", ".join(f"{pre}{f} {w}w" for f, w in files)
        new = tag.replace(src, pre + files[-1][0], 1)
        new = re.sub(r'\s(?:srcset|sizes|width|height)="[^"]*"', "", new)
        new = new[:-2] + f' srcset="{srcset}" sizes="{SIZES_PORTRAIT if portrait else SIZES_WIDE}" width="{W}" height="{H}"/>' if new.endswith("/>") else new[:-1] + f' srcset="{srcset}" sizes="{SIZES_PORTRAIT if portrait else SIZES_WIDE}" width="{W}" height="{H}">'
        return new
    s = IMG.sub(rep, s)
    def absu(m):
        name = m.group(1)
        if not os.path.exists(os.path.join(SRC, name + ".jpg")): return m.group(0)
        if name not in cache: cache[name] = build(name)
        return "https://maioris.net/assets/photos/" + cache[name][0][-1][0]
    return re.sub(r'https://maioris\.net/assets/photos/([a-z0-9\-]+)\.jpg', absu, s)

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); cache = {}; n = 0
    for f in glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True):
        s = open(f, encoding="utf8").read(); t = convert(s, cache)
        if t != s: open(f, "w", encoding="utf8").write(t); n += 1
    print(f"{n} pages mises à jour, {len(cache)} photos")
