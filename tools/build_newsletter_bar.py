#!/usr/bin/env python3
"""Ajoute (idempotent) la barre d'inscription à la lettre MAIORIS Insights au-dessus du pied de page des pages publiques FR et EN.
Exclues : les pages qui ont déjà le formulaire de la lettre (Analyses), les pages de formulaire ou d'outil (contact, Partners, outils), la confidentialité.
L'envoi réutilise /assets/newsletter.js et /api/subscribe : consentement explicite non pré-coché, piège anti-robot, lien de politique de confidentialité.
Commande : python3 tools/build_newsletter_bar.py puis python3 tools/build_assets.py"""
import glob, html, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(HERE, "..", "site")
E = lambda s: html.escape(s, quote=True)
SKIP = ("contact.html", "partners.html", "partenaires.html", "creative-operations-intelligence", "creative-maturity-assessment", "brand-consistency-review", "brief-check", "evaluer-votre-brief", "self-assessment", "autodiagnostic", "privacy.html", "confidentialite.html", "how-engagement-works", "comment-se-deroule-une-mission")
T = {"en": dict(chip="Get the newsletter", chipx="Hide", lbl="MAIORIS Insights", t="One analysis a month, in your inbox.", email="Work email address", ph="Work email address", btn="Subscribe",
                consent="I agree to receive the MAIORIS Insights newsletter (one analysis a month) at this address. I can unsubscribe at any time.", priv="Privacy policy", privf="privacy.html",
                sending="Sending…", ok="Thank you, you are subscribed to MAIORIS Insights.", err="The subscription could not be completed. Please try again or write to hello@maioris.net.", need="Enter a valid email address and agree to receive the newsletter.", rate="Too many attempts. Please try again in an hour or write to hello@maioris.net."),
     "fr": dict(chip="Recevoir la lettre", chipx="Masquer", lbl="MAIORIS Insights", t="Une analyse par mois, dans votre boîte e-mail.", email="Adresse e-mail professionnelle", ph="Adresse e-mail professionnelle", btn="S'abonner",
                consent="J'accepte de recevoir la lettre MAIORIS Insights (une analyse par mois) à cette adresse. Je peux me désinscrire à tout moment.", priv="Politique de confidentialité", privf="confidentialite.html",
                sending="Envoi en cours…", ok="Merci, vous êtes inscrit(e) à MAIORIS Insights.", err="L'inscription n'a pas abouti. Réessayez ou écrivez à hello@maioris.net.", need="Saisissez une adresse e-mail valide et acceptez de recevoir la lettre.", rate="Trop de tentatives. Réessayez dans une heure ou écrivez à hello@maioris.net.")}
def bar(lang, depth):
    c = T[lang]; pref = "../" * depth
    return ('<!--nlbar--><div class="nlb-chip" hidden=""><a class="nlb-chip-a" data-label="newsletter-chip" data-rank="soft" data-track="cta_click" href="#nlb-t">%s</a><button aria-label="%s" class="nlb-chip-x" type="button"><span aria-hidden="true">×</span></button></div><section aria-labelledby="nlb-t" class="nlb"><div class="wrap nlb-in"><div class="nlb-txt"><p class="lbl">%s</p><h2 class="nlb-t" id="nlb-t">%s</h2></div>'
            '<form class="nl-form nlb-form" data-lang="%s" data-sending="%s" data-ok="%s" data-err="%s" data-need="%s" data-rate="%s" novalidate="">'
            '<div class="nlb-row"><label class="sr" for="nl-email">%s</label><input autocomplete="email" id="nl-email" name="email" placeholder="%s" required="" type="email"/><button class="btn" type="submit">%s</button></div>'
            '<div aria-hidden="true" class="nl-hp"><label>Website<input autocomplete="off" name="website" tabindex="-1" type="text"/></label></div>'
            '<label class="nl-consent nlb-consent"><input name="consent" required="" type="checkbox"/><span>%s <a href="%s%s">%s</a>.</span></label>'
            '<p class="nl-status" role="status" aria-live="polite"></p></form></div></section><!--/nlbar-->\n') % (
            E(c["chip"]), E(c["chipx"]), E(c["lbl"]), E(c["t"]), lang, E(c["sending"]), E(c["ok"]), E(c["err"]), E(c["need"]), E(c["rate"]), E(c["email"]), E(c["ph"]), E(c["btn"]), E(c["consent"]), pref, c["privf"], E(c["priv"]))
import sys
CHECK = "--check" in sys.argv
missing = []
n = 0
for fp in sorted(glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True)):
    rel = os.path.relpath(fp, SITE).replace(os.sep, "/")
    if not (rel.startswith("fr/") or rel.startswith("en/")) or "/admin/" in rel or any(x in rel for x in SKIP): continue
    t = o = open(fp, encoding="utf8").read()
    if CHECK:
        if 'class="nl-form"' not in t and "</main>" in t and "<footer" in t and 'class="nlb"' not in t: missing.append(rel)
        continue
    t = re.sub(r"\n?<!--nlbar-->.*?<!--/nlbar-->\n", "", t, flags=re.S)
    if 'class="nl-form"' in t or "</main>" not in t or "<footer" not in t: 
        if t != o: open(fp, "w", encoding="utf8").write(t)
        continue
    lang = rel[:2]; depth = rel.count("/") - 1
    t = t.replace("</main>", "</main>\n" + bar(lang, depth), 1)
    if "/assets/newsletter.js" not in t:
        t = re.sub(r'(<script defer="" src="/assets/site\.[0-9a-f]{8}\.js"></script>)', lambda m: m.group(1) + '<script defer="" src="/assets/newsletter.js"></script>', t, count=1)
    if t != o: open(fp, "w", encoding="utf8").write(t); n += 1
if CHECK:
    if missing: print("pages sans barre de lettre :", ", ".join(missing)); sys.exit(1)
    print("barre de lettre présente sur toutes les pages concernées"); sys.exit(0)
print("barre de lettre : %d pages" % n)
