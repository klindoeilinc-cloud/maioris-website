#!/usr/bin/env python3
"""Prépare l'image du héro de l'accueil à partir de l'original fourni par le propriétaire (tools/source/hero-architecture-original.webp).
L'image est utilisée telle que fournie (aucun fond bleu ajouté, aucun étalonnage ; grade() reste disponible si besoin).
Sortie : site/assets/img/hero-architecture-<empreinte>.webp (bureau et mobile).
Commande : python3 tools/build_hero_image.py ; reporter les noms affichés dans site/assets/site.css (bloc « héro image »)."""
import hashlib, io, os
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(HERE, "source", "hero-architecture-original.webp"); OUT = os.path.join(HERE, "..", "site", "assets", "img")
def grade(im):
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    w = np.clip(((R + G) / 2 - 0.02) / 0.96, 0, 1)
    k = np.clip(B / 0.98, 0, 1)
    brand = np.array([0x24, 0x3A, 0xFF], np.float32)[None, None, :] / 255
    out = brand * k[..., None] * (1 - w[..., None]) + a * w[..., None]
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))
def save(im, prefix, q):
    buf = io.BytesIO(); im.save(buf, "WEBP", quality=q, method=6); data = buf.getvalue()
    name = "%s-%s.webp" % (prefix, hashlib.sha256(data).hexdigest()[:8])
    for old in os.listdir(OUT):
        if old.startswith(prefix + "-") and old != name: os.remove(os.path.join(OUT, old))
    open(os.path.join(OUT, name), "wb").write(data); return name, len(data)
if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    g = Image.open(SRC).convert('RGB'); W, H = g.size  # image d'origine, sans étalonnage
    d = g.resize((1920, round(1920 * H / W)), Image.LANCZOS)
    print(*save(d, "hero-architecture", 80))
