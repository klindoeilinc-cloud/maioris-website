#!/usr/bin/env python3
"""Sémantique des titres : un titre doit être un titre (<h2>), pas un paragraphe stylé (<p class="h2">).
Les lecteurs d'écran et le plan de page (WCAG 1.3.1, 2.4.6) s'appuient sur les niveaux de titre. Idempotent.
Commande : python3 tools/build_headings.py [--check]"""
import glob, os, re, sys
SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
P = re.compile(r'<p class="(h2(?: [^"]*)?)"([^>]*)>(.*?)</p>', re.S)
def convert(s): return P.sub(lambda m: f'<h2 class="{m.group(1)}"{m.group(2)}>{m.group(3)}</h2>', s)
if __name__ == "__main__":
    bad = []
    for f in sorted(glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True)):
        s = open(f, encoding="utf8").read(); t = convert(s)
        if t != s:
            bad.append(os.path.relpath(f, SITE))
            if "--check" not in sys.argv: open(f, "w", encoding="utf8").write(t)
    if "--check" in sys.argv and bad: print("titres à convertir :", ", ".join(bad[:5])); sys.exit(1)
    print(len(bad), "pages converties")
