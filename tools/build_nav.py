#!/usr/bin/env python3
"""Navigation principale à six entrées, idempotente, sur toutes les pages qui ont l'en-tête.
Retire « Secteurs / Industries » (déjà dans le pied de page) et « Insights » de l'en-tête,
et place « Insights » dans la colonne « Cabinet / Firm » du pied de page pour qu'il reste lié depuis chaque page.
Commande : python3 tools/build_nav.py [--check]"""
import glob, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
DROP = {"Secteurs", "Industries", "Insights"}
NAV = re.compile(r'(<nav[^>]*id="nav"[^>]*><ul>)(.*?)(</ul>)', re.S)
LI = re.compile(r'<li>(<a[^>]*href="([^"]*)"[^>]*>([^<]*)</a>)</li>')
FT = re.compile(r'(<p class="ft-h">(?:Cabinet|Firm)</p><ul>)(.*?)(</ul>)', re.S)

def convert(s):
    m = NAV.search(s)
    if not m: return s
    keep, moved = [], None
    for li in re.findall(r'<li>.*?</li>', m.group(2), re.S):
        a = LI.fullmatch(li)
        if a and a.group(3) in DROP:
            if a.group(3) == "Insights": moved = a.group(2)
        else: keep.append(li)
    s = s[:m.start(2)] + "".join(keep) + s[m.end(2):]
    f = FT.search(s)
    if f and moved and f'href="{moved}"' not in f.group(2):
        label = "Insights"
        items = f.group(2)
        k = items.find("</li>", items.find('Secteurs') if 'Secteurs' in items else items.find('Industries'))
        ins = f'<li><a href="{moved}">{label}</a></li>'
        items = items[:k + 5] + ins + items[k + 5:] if k > 0 else items + ins
        s = s[:f.start(2)] + items + s[f.end(2):]
    # lien « Tarifs / Pricing » sous « Niveaux d'accompagnement / Levels of engagement » dans le pied de page
    for lvl, tail, new in (("accompagnement/niveaux-d-accompagnement.html", "Niveaux d'accompagnement", "tarifs.html"), ("niveaux-d-accompagnement.html", "Niveaux d'accompagnement", "../tarifs.html"),
                           ("advisory/levels.html", "Levels of engagement", "pricing.html"), ("levels.html", "Levels of engagement", "../pricing.html")):
        mm = re.search(r'<li><a href="((?:[^"]*/)?' + re.escape(lvl) + r')">' + re.escape(tail) + r'</a></li>', s)
        if mm and mm.group(1).endswith(lvl) and (mm.group(1) == lvl or mm.group(1)[:-len(lvl)].endswith("/") or mm.group(1)[:-len(lvl)] == ""):
            pre = mm.group(1)[:-len(lvl)]
            href = pre + new if not new.startswith("../") else new
            label = "Tarifs" if new.endswith("tarifs.html") else "Pricing"
            li = f'<li><a href="{href}">{label}</a></li>'
            if li not in s:
                s = s[:mm.end()] + li + s[mm.end():]
            break
    return s

def main(check):
    bad = []
    for p in sorted(glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)):
        s = open(p, encoding="utf-8").read(); n = convert(s)
        if n != s:
            if check: bad.append(os.path.relpath(p, ROOT))
            else: open(p, "w", encoding="utf-8").write(n)
    if check and bad: print("navigation à resynchroniser :", ", ".join(bad[:5]), "…" if len(bad) > 5 else ""); sys.exit(1)
if __name__ == "__main__": main("--check" in sys.argv)
