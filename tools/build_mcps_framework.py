#!/usr/bin/env python3
"""Génère « Le cadre MCPS en une page » : deux PDF (FR, EN) et leurs pages de téléchargement en accès libre.
Le contenu reprend uniquement ce que la page Système d'intelligence expose déjà publiquement ; aucun détail interne de MCPS, aucun chiffre ni résultat client.
Commande : python3 tools/build_mcps_framework.py puis python3 tools/finalize.py
Prérequis : Node.js avec Playwright (Chromium) pour le rendu PDF."""
import html, json, os, re, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); SITE = os.path.join(HERE, "..", "site")
E = lambda s, q=True: html.escape(s, quote=q)
def rd(p): return open(os.path.join(SITE, p), encoding="utf8").read()
def wr(p, t): open(os.path.join(SITE, p), "w", encoding="utf8").write(t)
DATE = "2026-12-04"; VER = "v1"
SHELL = {"fr": "fr/analyses/mesurer-investissement-creatif.html", "en": "en/insights/measuring-creative-roi.html"}
DOC = {"fr": "assets/docs/maioris-mcps-cadre-fr-%s.pdf" % VER, "en": "assets/docs/maioris-mcps-framework-en-%s.pdf" % VER}
PAGE = {"fr": "fr/cadre-mcps.html", "en": "en/mcps-framework.html"}
URL = {"fr": "https://maioris.net/fr/cadre-mcps", "en": "https://maioris.net/en/mcps-framework"}

C = {
 "fr": dict(
  title="Le cadre MCPS en une page", seo="Le cadre MCPS en une page, à télécharger | MAIORIS",
  desc="Le cadre MCPS (MAIORIS Creative Performance System) en une page : le cycle en sept temps, les six étapes et cinq questions à se poser. Accès libre, PDF.",
  lead="MCPS (MAIORIS Creative Performance System) est la méthode qui structure chaque mission de MAIORIS. Ce document en présente le cadre, en accès libre.",
  defn="MCPS (MAIORIS Creative Performance System) est la méthode qui structure chaque mission de MAIORIS. Elle relie intelligence créative, stratégie, systèmes, IA et mesure en un seul cycle.",
  cyc_h="Le cycle", cyc_s="Sept temps, trois points de décision humains.",
  steps=[("Observer", "Comprendre le contexte, les données, les comportements et les contraintes."), ("Diagnostiquer", "Trouver le vrai problème et le principal goulot d'étranglement."), ("Prioriser", "Choisir les interventions à plus forte valeur."), ("Concevoir", "Construire la réponse stratégique, créative et opérationnelle."), ("Gouverner", "Fixer les responsabilités, les validations et les règles de décision."), ("Exécuter", "Réaliser avec les équipes, les partenaires et les outils."), ("Mesurer et améliorer", "Suivre les écarts, apprendre et améliorer en continu.")],
  st_h="Les six étapes", st_s="Une chaîne, pas un menu.",
  lab=("Finalité", "Question stratégique", "Résultat attendu"),
  stages=[("1 · Creative Intelligence", "Fonder les décisions créatives sur une compréhension documentée du marché, des audiences et de la concurrence.", "Que savons-nous réellement, et que supposons-nous seulement ?", "Une lecture documentée du contexte, où chaque affirmation porte son statut."),
          ("2 · Creative Strategy", "Transformer la compréhension en choix : positionnement, priorités et direction créative alignés sur l'activité.", "Que choisissons-nous, et que laissons-nous de côté ?", "Des choix et des priorités stratégiques écrits."),
          ("3 · Creative System", "Concevoir l'organisation qui porte la stratégie : rôles, flux et ressources.", "Comment la fonction créative doit-elle être construite pour porter cette stratégie ?", "Une architecture créative définie : rôles, responsabilités, flux et allocation des ressources."),
          ("4 · Creative Operating System", "Rendre explicite et reproductible la façon de décider et de valider le travail.", "Qui décide quoi, sur quels critères, et comment le travail circule-t-il ?", "Règles de gouvernance, processus de brief et de validation, droits de décision."),
          ("5 · AI Creative Infrastructure", "Utiliser l'IA pour augmenter les capacités et améliorer les flux de travail, sous contrôle humain.", "Où l'IA aide-t-elle, et qui reste responsable ?", "Une classification des tâches (automatisable, assistée par IA, expertise humaine, validation obligatoire) et les règles qui l'entourent."),
          ("6 · Creative Performance", "Savoir si le système fonctionne, et l'adapter.", "Comment savons-nous que cela fonctionne, et que changeons-nous ensuite ?", "Des indicateurs définis avant le début du travail, et une routine pour les revoir.")],
  q_h="Cinq questions avant d'ajouter des ressources",
  qs=["Vos briefs sont-ils réécrits après le lancement de la production ?", "Sait-on qui a le dernier mot sur une décision créative ?", "Les mêmes erreurs reviennent-elles d'un projet à l'autre ?", "La cohérence de votre marque dépend-elle de deux ou trois personnes ?", "Ajouter des ressources accélère-t-il encore quelque chose ?"],
  q_note="Plusieurs réponses positives, qui durent, appellent un diagnostic avant d'ajouter de la capacité. Le Creative Audit examine la fonction créative pour identifier ce qui limite réellement la performance.",
  foot="MAIORIS · Abidjan, Côte d'Ivoire · hello@maioris.net · maioris.net", edition="Document d'information, décembre 2026",
  incl_h="Ce que contient le document",
  incl=["La définition de MCPS en une phrase.", "Le cycle en sept temps et ses trois points de décision humains.", "Les six étapes : finalité, question stratégique, résultat attendu.", "Cinq questions à se poser avant d'ajouter des ressources."],
  dl="Télécharger le PDF", dl_meta="PDF · 3 pages · accès libre",
  more="Pour aller plus loin", more_a="Découvrir le système d'intelligence", more_h="systeme-intelligence.html", cta="Parler d'un enjeu stratégique", cta_h="contact.html",
  crumb_top="Ressources", hub="systeme-intelligence.html", cat="Ressources"),
 "en": dict(
  title="The MCPS framework on one page", seo="The MCPS framework on one page, free download | MAIORIS",
  desc="The MCPS framework (MAIORIS Creative Performance System) on one page: the seven step cycle, the six stages and five questions to ask. Free PDF download.",
  lead="MCPS (MAIORIS Creative Performance System) is the method behind every MAIORIS engagement. This document presents its framework, freely available.",
  defn="MCPS (MAIORIS Creative Performance System) is the method behind every MAIORIS engagement. It connects creative intelligence, strategy, systems, AI and measurement into one cycle.",
  cyc_h="The cycle", cyc_s="Seven steps, three human decision gates.",
  steps=[("Observe", "Understand context, data, behaviours and constraints."), ("Diagnose", "Find the real problem and the main bottleneck."), ("Prioritise", "Choose the interventions with the highest value."), ("Design", "Build the strategic, creative and operational response."), ("Govern", "Set responsibilities, approvals and decision rules."), ("Execute", "Deliver with teams, partners and tools."), ("Measure & improve", "Track gaps, learn, and improve continuously.")],
  st_h="The six stages", st_s="A chain, not a menu.",
  lab=("Purpose", "Strategic question", "Expected output"),
  stages=[("1 · Creative Intelligence", "Ground creative decisions in a documented understanding of market, audience and competition.", "What do we actually know, and what do we only assume?", "A documented reading of the context, with each statement carrying its status."),
          ("2 · Creative Strategy", "Turn understanding into choices: positioning, priorities and creative direction aligned with the business.", "What do we choose, and what do we leave aside?", "Written strategic choices and priorities."),
          ("3 · Creative System", "Design the organisation that carries the strategy: roles, flows and resources.", "How must the creative function be built to carry this strategy?", "A defined creative architecture: roles, responsibilities, flows and resource allocation."),
          ("4 · Creative Operating System", "Make the way decisions are taken and work is validated explicit and repeatable.", "Who decides what, on which criteria, and how does work move?", "Governance rules, briefing and approval processes, decision rights."),
          ("5 · AI Creative Infrastructure", "Use AI to augment capabilities and improve workflows, under human control.", "Where does AI help, and who remains accountable?", "A classification of tasks (automatable, AI assisted, human expertise, mandatory approval) and the rules around it."),
          ("6 · Creative Performance", "Know whether the system works, and adapt it.", "How do we know it works, and what do we change next?", "Indicators defined before the work starts, and a routine to review them.")],
  q_h="Five questions before adding resources",
  qs=["Are your briefs rewritten after production has started?", "Does anyone know who has the last word on a creative decision?", "Do the same mistakes come back from one project to the next?", "Does your brand consistency depend on two or three people?", "Does adding resources still speed anything up?"],
  q_note="Several yes answers that persist call for a diagnosis before adding capacity. The Creative Audit examines the creative function to identify what actually limits performance.",
  foot="MAIORIS · Abidjan, Côte d'Ivoire · hello@maioris.net · maioris.net", edition="Information document, December 2026",
  incl_h="What the document contains",
  incl=["The definition of MCPS in one sentence.", "The seven step cycle and its three human decision gates.", "The six stages: purpose, strategic question, expected output.", "Five questions to ask before adding resources."],
  dl="Download the PDF", dl_meta="PDF · 3 pages · free access",
  more="Go further", more_a="Discover the intelligence system", more_h="intelligence-system.html", cta="Discuss a strategic challenge", cta_h="contact.html",
  crumb_top="Resources", hub="intelligence-system.html", cat="Resources")}

CSS = """
@font-face{font-family:Geist;src:url(%s);font-weight:100 900}
@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;font:400 10.2pt/1.5 Geist,Arial,sans-serif;color:#0B1650}
.p{width:210mm;height:297mm;padding:16mm 17mm 14mm;position:relative;page-break-after:always;overflow:hidden}.p:last-child{page-break-after:auto}
.k{font:500 7.6pt/1 Geist,monospace;letter-spacing:.08em;text-transform:uppercase;color:#243AFF;margin:0 0 4mm}
h1{font:600 30pt/1.02 Geist,sans-serif;letter-spacing:-.04em;margin:0 0 6mm;color:#243AFF;max-width:140mm}h2{font:600 17pt/1.1 Geist,sans-serif;letter-spacing:-.03em;margin:0 0 2mm}
.defn{font:500 14.4pt/1.38 Geist,sans-serif;max-width:150mm;margin:0 0 14mm}.sub{color:#4A5280;margin:0 0 5mm}
.row{display:grid;grid-template-columns:9mm 46mm 1fr;gap:3mm;padding:5.6mm 0;font-size:11pt;border-top:.3mm solid #D5D9F2;align-items:baseline}.row b{font-weight:600}.row i{font-style:normal;color:#243AFF;font:500 8pt Geist,monospace}
.st{padding:3.1mm 0;border-top:.3mm solid #D5D9F2}.st h3{font:600 11.4pt/1.2 Geist,sans-serif;margin:0 0 1.6mm;color:#243AFF}.st dl{display:grid;grid-template-columns:30mm 1fr;gap:.6mm 3mm;margin:0}.st dt{font:500 7.2pt Geist,monospace;text-transform:uppercase;letter-spacing:.06em;color:#4A5280;padding-top:.5mm}.st dd{margin:0}
ol{margin:0 0 6mm;padding:0;list-style:none;counter-reset:q}ol li{counter-increment:q;padding:7mm 0 7mm 14mm;border-top:.3mm solid #D5D9F2;position:relative;font:500 11.6pt/1.3 Geist,sans-serif}ol li:before{content:counter(q);position:absolute;left:0;top:6.4mm;font:600 18pt Geist,sans-serif;color:#243AFF}
.note{background:#F2F4FF;border-left:1.2mm solid #243AFF;padding:6mm 7mm;margin:8mm 0 0;font-size:11.4pt}
.ft{position:absolute;left:17mm;right:17mm;bottom:11mm;border-top:.3mm solid #D5D9F2;padding-top:3mm;display:flex;justify-content:space-between;font:500 7.4pt Geist,monospace;color:#4A5280}
.mk{position:absolute;right:17mm;top:16mm;width:20mm;opacity:.95}
"""
SYM = '<svg class="mk" viewBox="385 213 1312 1311" fill="#243AFF"><path d="M385 213L670 379V1359L385 1524Z"/><path d="M750 424L1024 581L995 606V1131L1024 1156L750 1313Z"/><path d="M1332 424L1059 581L1087 606V1131L1059 1156L1332 1313Z"/><path d="M1697 213L1412 379V1359L1697 1524Z"/></svg>'

def pdf_html(lang):
    c = C[lang]; font = "file://" + os.path.abspath(os.path.join(SITE, "assets/fonts/geist-latin.woff2"))
    ft = '<div class="ft"><span>%s</span><span>%s</span></div>' % (E(c["foot"]), E(c["edition"]))
    p1 = '<section class="p">%s<p class="k">MAIORIS · MCPS</p><h1>%s</h1><p class="defn">%s</p><h2>%s</h2><p class="sub">%s</p>%s%s</section>' % (
        SYM, E(c["title"]), E(c["defn"]), E(c["cyc_h"]), E(c["cyc_s"]),
        "".join('<div class="row"><i>%02d</i><b>%s</b><span>%s</span></div>' % (i + 1, E(a), E(b)) for i, (a, b) in enumerate(c["steps"])), ft)
    p2 = '<section class="p"><p class="k">MCPS</p><h2>%s</h2><p class="sub">%s</p>%s%s</section>' % (E(c["st_h"]), E(c["st_s"]),
        "".join('<div class="st"><h3>%s</h3><dl><dt>%s</dt><dd>%s</dd><dt>%s</dt><dd>%s</dd><dt>%s</dt><dd>%s</dd></dl></div>' % (E(n), E(c["lab"][0]), E(a), E(c["lab"][1]), E(b), E(c["lab"][2]), E(d)) for n, a, b, d in c["stages"]), ft)
    p3 = '<section class="p"><p class="k">MAIORIS · MCPS</p><h2>%s</h2><p class="sub"> </p><ol>%s</ol><div class="note">%s</div>%s</section>' % (E(c["q_h"]), "".join("<li>%s</li>" % E(q) for q in c["qs"]), E(c["q_note"]), ft)
    return '<!doctype html><html lang="%s"><meta charset="utf-8"><title>%s</title><style>%s</style><body>%s%s%s</body></html>' % (lang, E(c["title"]), CSS % font, p1, p2, p3)

def render_pdfs():
    d = tempfile.mkdtemp(); spec = []
    for lang in ("fr", "en"):
        h = os.path.join(d, lang + ".html"); open(h, "w", encoding="utf8").write(pdf_html(lang)); spec.append([h, os.path.abspath(os.path.join(SITE, DOC[lang]))])
    js = os.path.join(d, "r.js"); open(js, "w").write("""const {chromium}=require('playwright');const s=JSON.parse(process.argv[2]);
(async()=>{const b=await chromium.launch();const p=await b.newPage();for(const [h,o] of s){await p.goto('file://'+h);await p.evaluate(()=>document.fonts.ready);await p.pdf({path:o,format:'A4',printBackground:true,preferCSSPageSize:true});}await b.close()})()""")
    os.makedirs(os.path.join(SITE, "assets/docs"), exist_ok=True)
    subprocess.check_call(["node", js, json.dumps(spec)], env=dict(os.environ, NODE_PATH=os.environ.get("NODE_PATH", "")))

def page(lang):
    c = C[lang]; o = "en" if lang == "fr" else "fr"; url = URL[lang]
    t = re.sub(r'(href|action)="\.\./', r'\1="', rd(SHELL[lang])); og = "https://maioris.net/assets/og/%s-%s.png" % (lang, "cadre-mcps" if lang == "fr" else "mcps-framework")
    t = re.sub(r"<title>.*?</title>", "<title>%s</title>" % E(c["seo"], False), t, count=1, flags=re.S)
    t = re.sub(r'<meta content="[^"]*" name="description"/>', '<meta content="%s" name="description"/>' % E(c["desc"]), t, count=1)
    t = re.sub(r'<link href="[^"]*" rel="canonical"/>', '<link href="%s" rel="canonical"/>' % url, t, count=1)
    fr_url, en_url = (URL["fr"], URL["en"])
    t = re.sub(r'<link href="[^"]*" hreflang="en" rel="alternate"/><link href="[^"]*" hreflang="fr" rel="alternate"/><link href="[^"]*" hreflang="x-default" rel="alternate"/>',
               '<link href="%s" hreflang="en" rel="alternate"/><link href="%s" hreflang="fr" rel="alternate"/><link href="%s" hreflang="x-default" rel="alternate"/>' % (en_url, fr_url, fr_url), t, count=1)
    t = t.replace(' aria-current="page"', "", 1)
    for prop, val in (("og:title", c["seo"]), ("og:description", c["desc"]), ("og:url", url)):
        t = re.sub(r'<meta content="[^"]*" property="%s"/>' % prop, '<meta content="%s" property="%s"/>' % (E(val), prop), t, count=1)
    t = re.sub(r'<meta content="[^"]*" property="og:image"/><meta content="[^"]*" name="twitter:image"/><meta content="1200" property="og:image:width"/><meta content="630" property="og:image:height"/><meta content="[^"]*" property="og:image:alt"/>',
               '<meta content="%s" property="og:image"/><meta content="%s" name="twitter:image"/><meta content="1200" property="og:image:width"/><meta content="630" property="og:image:height"/><meta content="%s" property="og:image:alt"/>' % (og, og, E(c["seo"])), t, count=1)
    ld = [{"@context": "https://schema.org", "@type": "CreativeWork", "name": c["title"], "description": c["desc"], "inLanguage": lang, "datePublished": DATE, "url": url,
           "author": {"@type": "Organization", "name": "MAIORIS"}, "publisher": {"@type": "Organization", "name": "MAIORIS"}, "isAccessibleForFree": True,
           "encoding": {"@type": "MediaObject", "contentUrl": "https://maioris.net/" + DOC[lang], "encodingFormat": "application/pdf"}},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "MAIORIS", "item": "https://maioris.net/%s/" % lang}, {"@type": "ListItem", "position": 2, "name": c["title"], "item": url}]}]
    t = re.sub(r'<script type="application/ld\+json">.*?</script>', lambda m: '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + "</script>", t, count=1, flags=re.S)
    t = re.sub(r'(<a class="lang"[^>]*href=")[^"]*(")', lambda m: m.group(1) + "../%s/%s.html" % (o, "cadre-mcps" if o == "fr" else "mcps-framework") + m.group(2), t, count=1)
    hero = ('<section class="hero sub" data-reveal=""><div class="wrap g12"><div class="crumb"><p class="lbl">%s</p></div> <h1 class="thesis s art-h">%s</h1><p class="lead">%s</p></div></section>') % (E(c["cat"]), E(c["title"]), E(c["lead"]))
    body = ('<section class="sec" data-reveal=""><div class="wrap"><article class="prose"><p class="lbl">%s</p><ul>%s</ul>'
            '<p class="cta-inline"><a class="btn" data-label="download-mcps-framework" data-rank="primary" data-track="cta_click" download="" href="/%s">%s</a> <span class="art-meta"><span>%s</span></span></p>'
            '<h2>%s</h2><p><a href="%s">%s</a></p><p class="cta-inline"><a class="btn" data-label="conversation" data-rank="soft" data-track="cta_click" href="%s">%s</a></p></article></div></section>') % (
        E(c["incl_h"]), "".join("<li>%s</li>" % E(x) for x in c["incl"]), DOC[lang], E(c["dl"]), E(c["dl_meta"]), E(c["more"]), c["more_h"], E(c["more_a"]), c["cta_h"], E(c["cta"]))
    a0 = t.index('<main id="main">'); a1 = t.index('<section class="sec nl"')
    t = t[:a0] + '<main id="main">\n' + hero + "\n" + body + "\n" + t[a1:]
    wr(PAGE[lang], t)

def sitemap():
    s = rd("sitemap.xml")
    if "cadre-mcps" in s: return
    alt = '<xhtml:link rel="alternate" hreflang="en" href="%s"/><xhtml:link rel="alternate" hreflang="fr" href="%s"/>' % (URL["en"], URL["fr"])
    s = s.replace("</urlset>", "".join('<url><loc>%s</loc><lastmod>%s</lastmod>%s</url>\n' % (URL[l], DATE, alt) for l in ("en", "fr")) + "</urlset>")
    wr("sitemap.xml", s)

if __name__ == "__main__":
    render_pdfs()
    for l in ("fr", "en"): page(l)
    sitemap()
    print("cadre MCPS : 2 PDF, 2 pages")
