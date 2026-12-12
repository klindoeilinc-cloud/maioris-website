#!/usr/bin/env python3
"""Étape finale unique, idempotente, à lancer après toute génération de pages et à chaque déploiement :
00. pages Tarifs / Pricing (habillage d'une page existante, montants déjà publiés),
0. navigation à six entrées (Insights dans le pied de page),
0b. page racine maioris.net/ régénérée depuis l'accueil français (elle ne doit plus jamais dériver),
1. barre d'inscription à la lettre (ajoutée après coup, donc perdue quand une page est régénérée),
2. balises email_off (Cloudflare ne doit pas réécrire les e-mails),
3. CSS et JavaScript versionnés par empreinte.
Commande : python3 tools/finalize.py
Cloudflare Pages : renseigner cette commande comme « Build command » (dossier de sortie : site)."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for step in ("build_pricing_page.py", "build_photos.py", "build_headings.py", "build_nav.py", "build_root_home.py", "build_newsletter_bar.py", "email_off.py", "build_assets.py"):
    r = subprocess.run([sys.executable, os.path.join(HERE, step)], capture_output=True, text=True)
    if r.returncode: print(step, "a échoué :\n", r.stdout, r.stderr); sys.exit(1)
    print(step, "ok")
# contrôle final : le déploiement doit échouer plutôt que de publier des pages sans barre
for step, arg in (("build_nav.py", "--check"), ("build_newsletter_bar.py", "--check"), ("email_off.py", "--check"), ("build_root_home.py", "--check")):
    r = subprocess.run([sys.executable, os.path.join(HERE, step), arg], capture_output=True, text=True)
    if r.returncode: print(r.stdout); sys.exit(1)
print("finalisation terminée")
