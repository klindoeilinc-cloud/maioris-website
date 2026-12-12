#!/usr/bin/env python3
"""Génère la page racine site/index.html (celle que voit un visiteur sur maioris.net) à partir de l'accueil français site/fr/index.html.
Avant ce script, la racine était une copie à part qui ne recevait aucune mise à jour (ancien écran d'intro, pas de lien Partners, pas de barre lettre...).
Seuls les chemins relatifs changent : « ../x » devient « x » et « page.html » devient « fr/page.html ». Le reste est identique.
Commande : python3 tools/build_root_home.py [--check]   (--check : échoue si la racine n'est pas à jour)"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(HERE, "..", "site")
SRC, DST = os.path.join(SITE, "fr", "index.html"), os.path.join(SITE, "index.html")
ATTR = re.compile(r'(\s(?:href|src|action|poster|data-src)=")([^"]*)(")')
def rewrite(m):
    v = m.group(2)
    if not v or re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|/|#|\?)", v, re.I): return m.group(0)
    return m.group(1) + (v[3:] if v.startswith("../") else "fr/" + v) + m.group(3)
def build():
    s = open(SRC, encoding="utf-8").read()
    return ATTR.sub(rewrite, s)
if __name__ == "__main__":
    out = build(); cur = open(DST, encoding="utf-8").read() if os.path.exists(DST) else ""
    if "--check" in sys.argv:
        if out != cur: print("site/index.html n'est pas synchronisé avec site/fr/index.html"); sys.exit(1)
        print("build_root_home.py ok"); sys.exit(0)
    if out != cur: open(DST, "w", encoding="utf-8").write(out)
    print("build_root_home.py", "mis à jour" if out != cur else "déjà à jour")
