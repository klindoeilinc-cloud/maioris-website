#!/usr/bin/env python3
"""Contrôle qualité du site statique (bibliothèque standard uniquement).

Usage :  python3 tools/qa.py            (depuis la racine du dépôt)
Code de sortie 1 si une erreur est trouvée. Les avertissements ne font pas échouer.
Contrôles : liens internes, ancres, balises uniques (title, description, canonical, h1),
hreflang réciproques, JSON-LD valide, images sans alt, tirets cadratins dans le texte visible,
sitemap, redirections, fichiers référencés.
"""
import glob, json, os, re, sys
from collections import defaultdict
from xml.dom import minidom

SITE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
BASE = "https://maioris.net"
errors, warnings = [], []
PRESELECT = {"diagnostic", "audit", "advice", "brand", "growth", "cos", "t90", "claas"}
def err(m): errors.append(m)
def warn(m): warnings.append(m)

files = sorted(f for f in glob.glob(os.path.join(SITE, "**", "*.html"), recursive=True) if os.sep + "admin" + os.sep not in f and os.sep + "editorial-shell" + os.sep not in f)  # administration privée et gabarits des fonctions : hors contrôles éditoriaux (leurs références d'assets sont vérifiées plus bas)
rel = lambda f: os.path.relpath(f, SITE).replace(os.sep, "/")
pages = {rel(f): open(f, encoding="utf8").read() for f in files}

def visible(t):
    return re.sub(r"(?s)<(style|script|svg)\b.*?</\1>", "", t)

def route(path):
    """URL publique d'un fichier html (Cloudflare Pages : sans .html, index à la racine du dossier)."""
    p = path[:-5] if path.endswith(".html") else path
    if p == "index": return "/"
    if p.endswith("/index"): return "/" + p[:-5]
    return "/" + p

titles, descs = defaultdict(list), defaultdict(list)
canon_of = {}
alts_of = {}
for p, t in pages.items():
    if p == "404.html": continue
    m = re.search(r"<title>(.*?)</title>", t, re.S)
    if not m: err(f"{p}: pas de <title>")
    else: titles[m.group(1).strip()].append(p)
    m = re.search(r'<meta content="([^"]*)" name="description"', t)
    if not m: err(f"{p}: pas de meta description")
    else:
        descs[m.group(1).strip()].append(p)
        if len(m.group(1)) > 320: warn(f"{p}: description très longue ({len(m.group(1))} caractères)")
    c = re.findall(r'<link href="([^"]*)" rel="canonical"', t)
    if len(c) != 1: err(f"{p}: {len(c)} canonical")
    else: canon_of[p] = c[0]
    if t.count("<h1") != 1: err(f"{p}: {t.count('<h1')} balises h1")
    alts_of[p] = dict((h, u) for u, h in re.findall(r'<link href="([^"]*)" hreflang="([^"]*)" rel="alternate"', t))
    for im in re.findall(r"<img(?![^>]*\balt=)[^>]*>", t): err(f"{p}: image sans alt: {im[:70]}")
    v = visible(t)
    if re.search(r"[—–]", v): err(f"{p}: tiret cadratin ou demi-cadratin dans le texte visible")
    if not re.search(r"<html[^>]*\blang=", t): err(f"{p}: attribut lang manquant")
    for m in re.finditer(r'<script type="application/ld\+json">(.*?)</script>', t, re.S):
        try: json.loads(m.group(1))
        except Exception as e: err(f"{p}: JSON-LD invalide ({e})")
def own(p): return canon_of.get(p) == BASE + route(p)
def lang_of(p): return p.split("/")[0] if p.split("/")[0] in ("fr", "en") else "fr"
for k, v in titles.items():
    v = [p for p in v if own(p)]  # une page dont le canonical pointe ailleurs (ex. index.html vers /fr/) n'est pas un doublon
    for lg in ("fr", "en"):
        same = [p for p in v if lang_of(p) == lg]
        if len(same) > 1: err("titre en double dans la même langue: %r sur %s" % (k[:60], ", ".join(same)))
    if len({lang_of(p) for p in v}) > 1: warn("même titre en FR et EN (nom propre ?): %r" % k[:60])
for k, v in descs.items():
    v = [p for p in v if own(p)]
    for lg in ("fr", "en"):
        same = [p for p in v if lang_of(p) == lg]
        if len(same) > 1: warn("description en double sur %s" % ", ".join(same))

# routes dynamiques de la section éditoriale : l'accueil et les cinq rubriques, servis par site/functions/[lang]/perspectives/[[path]].js
FN = os.path.join(SITE, "functions", "[lang]", "perspectives", "[[path]].js")
DYNAMIC_ROUTES = set()
if os.path.isfile(FN):
    cat_src = open(os.path.join(SITE, "functions", "_lib", "editorial", "taxonomy.js"), encoding="utf8").read()
    slugs = re.findall(r'slug: "([a-z-]+)"', cat_src)
    for lg in ("fr", "en"):
        DYNAMIC_ROUTES.add("/%s/perspectives" % lg)
        for sl in slugs: DYNAMIC_ROUTES.add("/%s/perspectives/%s" % (lg, sl))
    if len(slugs) != 5: err("taxonomie : cinq rubriques attendues, %d trouvées" % len(slugs))

# liens internes et ancres
ids = {p: set(re.findall(r'\bid="([^"]+)"', t)) for p, t in pages.items()}
for p, t in pages.items():
    for m in re.finditer(r'(?:href|src)="([^"#?]*)(#[^"]*)?"', t):
        u, frag = m.group(1), m.group(2)
        if re.match(r"(https?:|mailto:|tel:|data:)", u) or "'" in u or "+" in u or u.startswith("//"): continue
        target = os.path.normpath(os.path.join(os.path.dirname(os.path.join(SITE, p)), u)) if u and not u.startswith("/") else os.path.join(SITE, u.lstrip("/")) if u else os.path.join(SITE, p)
        if re.match(r"^/(fr|en)/perspectives(/|$)", u) and u.rstrip("/") in DYNAMIC_ROUTES: continue   # routes servies par une fonction (voir plus bas)
        cands = [target, target + ".html", os.path.join(target, "index.html")]
        hit = next((c for c in cands if os.path.isfile(c)), None)
        if not hit: err(f"{p}: lien cassé {u}"); continue
        if frag and hit.endswith("contact.html") and frag[1:] in PRESELECT: continue  # gérées par site.js (présélection de l'accompagnement)
        if frag and hit.endswith(".html"):
            tp = rel(hit)
            if frag[1:] and frag[1:] not in ids.get(tp, set()): err(f"{p}: ancre {frag} introuvable dans {tp}")

# hreflang réciproques
by_canon = {c: p for p, c in canon_of.items()}
for p, a in alts_of.items():
    for lang, u in a.items():
        if lang == "x-default": continue
        q = by_canon.get(u)
        if q is None: err(f"{p}: hreflang {lang} vers une page inconnue {u}"); continue
        if canon_of.get(p) not in alts_of[q].values(): err(f"{p}: hreflang non réciproque avec {q}")
for p, c in canon_of.items():
    if p in alts_of and canon_of[p] not in alts_of[p].values(): warn(f"{p}: absente de ses propres hreflang")

# sitemap
sm = open(os.path.join(SITE, "sitemap.xml"), encoding="utf8").read()
try: minidom.parseString(sm)
except Exception as e: err(f"sitemap.xml invalide: {e}")
locs = set(re.findall(r"<loc>([^<]+)</loc>", sm))
for p, c in canon_of.items():
    if c not in locs: warn(f"{p}: absente du sitemap ({c})")
for l in locs:
    if l not in set(canon_of.values()): warn(f"sitemap: URL sans page correspondante {l}")

# redirections
for line in open(os.path.join(SITE, "_redirects"), encoding="utf8"):
    if line.startswith("#") or not line.strip(): continue
    parts = line.split()
    if len(parts) < 2: continue
    dest = parts[1].split("?")[0].strip("/")
    if dest and not any(os.path.isfile(os.path.join(SITE, dest + s)) for s in ("", ".html", "/index.html")):
        err(f"_redirects: destination introuvable {parts[1]}")

# Cloudflare ne doit pas transformer les e-mails en /cdn-cgi/l/email-protection (voir tools/email_off.py)
import subprocess as _sp
if _sp.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "email_off.py"), "--check"], capture_output=True).returncode:
    err("pages sans <!--email_off--> : lancer python3 tools/email_off.py")

# la barre de la lettre est ajoutée après coup : toute régénération de page qui la perd doit faire échouer le contrôle
_nn = _sp.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_nav.py"), "--check"], capture_output=True, text=True)
if _nn.returncode: err("navigation : " + _nn.stdout.strip() + " : lancer python3 tools/build_nav.py")
_rr = _sp.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_root_home.py"), "--check"], capture_output=True, text=True)
if _rr.returncode: err("racine : " + _rr.stdout.strip() + " : lancer python3 tools/build_root_home.py")
_r = _sp.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "build_newsletter_bar.py"), "--check"], capture_output=True, text=True)
if _r.returncode: err(_r.stdout.strip() + " : lancer python3 tools/build_newsletter_bar.py puis tools/build_assets.py")

# fichiers référencés par les css
css = open(os.path.join(SITE, "assets", "site.css"), encoding="utf8").read()
for u in re.findall(r"url\((/assets/[^)]+)\)", css):
    if not os.path.isfile(os.path.join(SITE, u.lstrip("/"))): err(f"site.css: fichier introuvable {u}")

# CSS et JavaScript partagés : versionnés par empreinte (voir tools/build_assets.py)
import hashlib
def dig(name): return hashlib.sha256(open(os.path.join(SITE, "assets", name), encoding="utf8").read().encode("utf8")).hexdigest()[:8]
for ext in ("css", "js"):
    h = dig("site." + ext)
    if not os.path.isfile(os.path.join(SITE, "assets", "site.%s.%s" % (h, ext))):
        err("assets/site.%s à jour mais site.%s.%s est absent : lancez python3 tools/build_assets.py" % (ext, h, ext))
    for p, t in pages.items():
        if p == "404.html": continue
        refs = set(re.findall(r"/assets/site\.([0-9a-f]{8})\.%s" % ext, t))
        if refs and refs != {h}: err("%s: référence périmée à site.%s : lancez python3 tools/build_assets.py" % (p, "/".join(sorted(refs))))
        if not refs and ext == "css": err("%s: aucune feuille de style partagée" % p)

# Outils : bundles définis dans tools/bundles.py, publiés en <nom>.<empreinte>.js ou .css
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bundles
for name, (src_, ext) in bundles.all_bundles().items():
    h = hashlib.sha256(src_.encode("utf8")).hexdigest()[:8]
    if not os.path.isfile(os.path.join(SITE, "assets", "%s.%s.%s" % (name, h, ext))):
        err("src/ à jour mais assets/%s.%s.%s est absent : lancez python3 tools/build_assets.py" % (name, h, ext))
    for p, t in pages.items():
        refs = set(re.findall(r"/assets/%s\.([0-9a-f]{8})\.%s" % (name, ext), t))
        if refs and refs != {h}: err("%s: référence périmée à %s.%s : lancez python3 tools/build_assets.py" % (p, name, "/".join(sorted(refs))))

# Bloc partagé des outils (tools/sync_tools.py) : présent et identique sur les pages d'outils et sur Insights
for lang, names in (("fr", ("evaluer-votre-brief", "autodiagnostic", "creative-operations-intelligence", "creative-maturity-assessment", "brand-consistency-review", "analyses")), ("en", ("brief-check", "self-assessment", "creative-operations-intelligence", "creative-maturity-assessment", "brand-consistency-review", "insights"))):
    for n in names:
        t = pages.get("%s/%s.html" % (lang, n), "")
        if "<!--tools-next-->" not in t: err("%s/%s.html: bloc « outils » absent : lancez python3 tools/sync_tools.py" % (lang, n)); continue
        for target in ("evaluer-votre-brief" if lang == "fr" else "brief-check", "autodiagnostic" if lang == "fr" else "self-assessment", "creative-operations-intelligence", "creative-maturity-assessment", "brand-consistency-review"):
            if n != target and (target + ".html") not in t.split("<!--tools-next-->")[1]: err("%s/%s.html: le bloc « outils » ne mène pas vers %s" % (lang, n, target))

# gabarits de la section éditoriale : références d'assets à jour (le reste des contrôles ne s'applique pas à des gabarits)
for gf in sorted(glob.glob(os.path.join(SITE, "editorial-shell", "*.html"))):
    gt = open(gf, encoding="utf8").read()
    for name, (src_, ext) in bundles.all_bundles().items():
        refs = set(re.findall(r"/assets/%s\.([0-9a-f]{8})\.%s" % (name, ext), gt)); h = hashlib.sha256(src_.encode("utf8")).hexdigest()[:8]
        if refs and refs != {h}: err("editorial-shell/%s: référence périmée à %s.%s : lancez python3 tools/build_assets.py" % (os.path.basename(gf), name, "/".join(sorted(refs))))
    for ext, nm in (("css", "site"), ("js", "site")):
        refs = set(re.findall(r"/assets/site\.([0-9a-f]{8})\.%s" % ext, gt)); h = dig("site." + ext)
        if refs and refs != {h}: err("editorial-shell/%s: référence périmée à site.%s" % (os.path.basename(gf), ext))
print(f"{len(pages)} pages analysées")
for w in warnings: print("AVERTISSEMENT", w)
for e in errors: print("ERREUR", e)
print(f"{len(errors)} erreur(s), {len(warnings)} avertissement(s)")
sys.exit(1 if errors else 0)
