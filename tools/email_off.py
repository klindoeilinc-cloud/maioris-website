#!/usr/bin/env python3
"""Empêche Cloudflare de transformer les adresses e-mail en liens /cdn-cgi/l/email-protection (illisibles pour Google, 404 à l'exploration).
Insère <!--email_off--> après <body> et <!--/email_off--> avant </body> dans chaque page. Idempotent.
Commande : python3 tools/email_off.py [--check]"""
import glob, os, re, sys
SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
OPEN, CLOSE = "<!--email_off-->", "<!--/email_off-->"
def files():
    out = glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True)
    return sorted(f for f in out if "/assets/" not in f.replace(os.sep, "/"))
def patch(t):
    if OPEN in t or "<body" not in t or "</body>" not in t: return t
    t = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + OPEN, t, count=1)
    i = t.rindex("</body>")
    return t[:i] + CLOSE + t[i:]
if __name__ == "__main__":
    check = "--check" in sys.argv; bad = []; n = 0
    for f in files():
        t = open(f, encoding="utf8").read()
        if "<body" not in t: continue
        u = patch(t)
        if u != t:
            bad.append(f)
            if not check: open(f, "w", encoding="utf8").write(u); n += 1
    if check and bad: print("pages sans email_off :", len(bad)); sys.exit(1)
    print("pages modifiées :", n)
