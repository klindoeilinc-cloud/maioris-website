#!/usr/bin/env python3
"""Page Tarifs (FR) et Pricing (EN), générées à partir de l'habillage d'une page existante (en-tête, pied de page, scripts).
Contenu : uniquement les montants et faits déjà publiés ailleurs sur le site (niveaux d'accompagnement, Creative Audit).
Aucun prix n'est inventé : les niveaux 2 et 3 restent « sur demande » et « sur proposition stratégique ».
Commande : python3 tools/build_pricing_page.py   (idempotente ; à lancer avant build_nav.py)"""
import json, os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
BASE = "https://maioris.net"

PAGES = {
    "fr": dict(
        shell="fr/partenaires.html", out="fr/tarifs.html", route="/fr/tarifs", alt_route="/en/pricing", alt_file="../en/pricing.html",
        lang="fr", locale="fr_FR", page="tarifs",
        title="Tarifs : ce que coûte un accompagnement MAIORIS | MAIORIS",
        desc="Les montants publiés des interventions MAIORIS, en FCFA : Creative Audit, Creative Direction, Campaign Architect, et ce que couvre chaque niveau.",
        crumb="Tarifs", h1="Ce que coûte un accompagnement MAIORIS.",
        lead="Trois niveaux, de l'intervention ponctuelle à la transformation à l'échelle de l'entreprise. Voici les montants déjà publiés, en FCFA, et ce que couvre chaque ligne. Chaque mission commence par un échange stratégique, puis une proposition écrite.",
        sec_lbl="Niveau 01 à 03", sec_h2="Les montants, ligne par ligne",
        price_lbl="Tarif", ind_lbl="Indication tarifaire",
        rows=[
            ("01", "Creative Audit", "Une mission indépendante de diagnostic stratégique du système créatif de l'organisation : blocages, opportunités et décisions créatives prioritaires.",
             "Durée : 7 à 10 jours ouvrés. Restitution : 60 à 90 minutes. Livrables : 5 documents stratégiques.", "750 000 FCFA", "Tarif", "accompagnement/creative-audit.html", "Voir le détail du Creative Audit →"),
            ("02", "Creative Direction", "Une direction stratégique senior pour une initiative, une campagne ou un projet. La production reste avec vos équipes ou vos partenaires.",
             "Livrables définis dans la proposition, pour chaque mission.", "À partir de 1 200 000 FCFA", "Indication tarifaire", "accompagnement/niveaux-d-accompagnement.html#interventions", "Voir le niveau 01 →"),
            ("03", "Campaign Architect", "L'architecture stratégique et créative d'une campagne à forte valeur, de la réflexion initiale au système créatif et aux orientations de performance.",
             "Livrables définis dans la proposition, pour chaque mission.", "À partir de 2 500 000 FCFA", "Indication tarifaire", "accompagnement/niveaux-d-accompagnement.html#interventions", "Voir le niveau 01 →"),
            ("04", "Fractional Creative Director", "Une direction créative externalisée pour les organisations qui ont besoin d'un leadership créatif stratégique sans recruter un directeur créatif à temps plein.",
             "Cadre défini lors d'un échange stratégique.", "Sur demande", "Indication tarifaire", "accompagnement/claas.html", "Découvrir Creative Leadership as a Service →"),
            ("05", "Enterprise Creative Intelligence", "Un accompagnement conçu sur mesure pour structurer ou transformer l'environnement créatif d'une organisation à grande échelle.",
             "La proposition dépend de la complexité organisationnelle, du périmètre stratégique et du niveau d'intervention attendu.", "Sur proposition stratégique", "Indication tarifaire", "accompagnement/niveaux-d-accompagnement.html#enterprise", "Voir le niveau 03 →"),
        ],
        notes_h="À savoir avant de nous écrire",
        notes=["Les montants sont exprimés en FCFA.",
               "« À partir de » est une indication : le périmètre de chaque mission est précisé lors d'un premier échange.",
               "Les interventions du niveau 01 relèvent de la direction et de la structuration stratégiques, non de la production.",
               "Les niveaux 02 et 03 sont chiffrés sur mesure, après un échange stratégique."],
        more="Le détail de chaque niveau, avec situation, intervention et résultat attendu, est dans les niveaux d'accompagnement.",
        more_a="accompagnement/niveaux-d-accompagnement.html", more_t="Voir les niveaux d'accompagnement →",
        cta_lbl="Conversation stratégique", cta_t="Parlez-nous de l'enjeu, ", cta_m="pas du brief.",
        cta_b="Parler d'un enjeu stratégique", cta_href="contact.html", cta_s="Un premier échange d'une trentaine de minutes. Sans présentation commerciale.",
        og="https://maioris.net/assets/og/fr-niveaux.png", ogalt="Tarifs MAIORIS",
        bc_root="MAIORIS", bc_home=BASE + "/fr/",
    ),
    "en": dict(
        shell="en/partners.html", out="en/pricing.html", route="/en/pricing", alt_route="/fr/tarifs", alt_file="../fr/tarifs.html",
        lang="en", locale="en_GB", page="pricing",
        title="Pricing: what working with MAIORIS costs | MAIORIS",
        desc="The published fees of MAIORIS engagements, in FCFA: Creative Audit, Creative Direction, Campaign Architect, and what each level covers.",
        crumb="Pricing", h1="What working with MAIORIS costs.",
        lead="Three levels, from a one-off intervention to transformation at the scale of the business. These are the fees already published, in FCFA, and what each line covers. Every engagement starts with a strategic conversation, then a written proposal.",
        sec_lbl="Level 01 to 03", sec_h2="The fees, line by line",
        price_lbl="Fee", ind_lbl="Pricing indication",
        rows=[
            ("01", "Creative Audit", "An independent strategic diagnosis of the organisation's creative system: blockers, opportunities and priority creative decisions.",
             "Duration: 7 to 10 working days. Readout: 60 to 90 minutes. Deliverables: 5 strategic documents.", "750 000 FCFA", "Fee", "advisory/creative-audit.html", "See the Creative Audit in detail →"),
            ("02", "Creative Direction", "Senior strategic direction for an initiative, a campaign or a project. Production stays with your teams or your partners.",
             "Deliverables are defined in the proposal, for each engagement.", "From 1 200 000 FCFA", "Pricing indication", "advisory/levels.html#interventions", "See level 01 →"),
            ("03", "Campaign Architect", "The strategic and creative architecture of a high value campaign, from first thinking to the creative system and performance direction.",
             "Deliverables are defined in the proposal, for each engagement.", "From 2 500 000 FCFA", "Pricing indication", "advisory/levels.html#interventions", "See level 01 →"),
            ("04", "Fractional Creative Director", "Externalised creative direction for organisations that need strategic creative leadership without hiring a full time creative director.",
             "Framework set in a strategic conversation.", "On request", "Pricing indication", "advisory/claas.html", "Discover Creative Leadership as a Service →"),
            ("05", "Enterprise Creative Intelligence", "Support designed to fit, to structure or transform an organisation's creative environment at scale.",
             "The proposal depends on organisational complexity, strategic scope and the level of intervention expected.", "On strategic proposal", "Pricing indication", "advisory/levels.html#enterprise", "See level 03 →"),
        ],
        notes_h="Good to know before you write to us",
        notes=["Fees are stated in FCFA.",
               "“From” is an indication: the scope of each engagement is set during a first conversation.",
               "The level 01 interventions relate to strategic direction and structuring, not to production.",
               "Levels 02 and 03 are priced to fit, after a strategic conversation."],
        more="The detail of each level, with situation, intervention and expected result, is in the levels of engagement.",
        more_a="advisory/levels.html", more_t="See the levels of engagement →",
        cta_lbl="Strategic conversation", cta_t="Tell us the challenge, ", cta_m="not the brief.",
        cta_b="Discuss a strategic challenge", cta_href="contact.html", cta_s="A first conversation of about thirty minutes. No pitch deck.",
        og="https://maioris.net/assets/og/en-levels.png", ogalt="MAIORIS pricing",
        bc_root="MAIORIS", bc_home=BASE + "/en/",
    ),
}


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("'", "&#x27;")


def main_html(c):
    li = []
    for n, name, what, scope, price, plbl, href, linkt in c["rows"]:
        li.append(
            f'<li class="lv"><span class="lv-n">{n}</span><div><h3 class="lv-t">{esc(name)}</h3><p class="lv-p">{esc(what)}</p>'
            f'<p class="lv-p" style="margin-top:12px">{esc(scope)}</p>'
            f'<p class="lv-p" style="margin-top:12px"><a class="link" href="{href}">{esc(linkt)}</a></p></div>'
            f'<p class="lv-price"><span>{esc(plbl)}</span><b>{esc(price)}</b></p></li>')
    notes = "".join(f"<li>{esc(x)}</li>" for x in c["notes"])
    return (
        '<main id="main">\n'
        f'<section class="hero sub" data-reveal=""><div class="wrap g12"><div class="crumb"><p class="lbl">{esc(c["crumb"])}</p></div>'
        f'<h1 class="thesis s">{esc(c["h1"])}</h1><p class="lead">{esc(c["lead"])}</p></div></section>\n'
        f'<section class="sec" id="tarifs" data-reveal=""><div class="wrap"><div class="lv-head"><p class="lbl">{esc(c["sec_lbl"])}</p>'
        f'<h2 class="h2">{esc(c["sec_h2"])}</h2></div><ul class="lv-list">{"".join(li)}</ul>'
        f'<p class="lv-note">{esc(c["more"])} <a class="link" href="{c["more_a"]}">{esc(c["more_t"])}</a></p></div></section>\n'
        f'<section class="sec alt" data-reveal=""><div class="wrap"><p class="lbl">{esc(c["notes_h"])}</p><ul class="lv-note-list" style="margin:16px 0 0;padding-left:20px;max-width:62ch;line-height:1.6">{notes}</ul></div></section>\n'
        f'<section class="sec closing" data-reveal=""><div class="wrap"><p class="lbl">{esc(c["cta_lbl"])}</p>\n'
        f'<p class="closing-t">{esc(c["cta_t"])}<mark class="sun">{esc(c["cta_m"])}</mark></p>\n'
        f'<div class="actions"><a class="btn" data-label="primary" data-rank="primary" data-track="cta_click" href="{c["cta_href"]}">{esc(c["cta_b"])}</a>'
        f'<span class="muted">{esc(c["cta_s"])}</span></div></div></section>\n'
        '</main>')


def ld(c):
    url = BASE + c["route"]
    return ('<script type="application/ld+json">' + json.dumps([
        {"@context": "https://schema.org", "@type": "WebPage", "name": c["title"].split(" | ")[0], "description": c["desc"], "inLanguage": c["lang"], "url": url,
         "publisher": {"@type": "Organization", "name": "MAIORIS", "logo": {"@type": "ImageObject", "url": BASE + "/assets/symbol.svg"}}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": c["bc_root"], "item": c["bc_home"]},
            {"@type": "ListItem", "position": 2, "name": c["crumb"], "item": url}]},
    ], ensure_ascii=False) + "</script>")


def build(c):
    src = open(os.path.join(ROOT, c["shell"]), encoding="utf8").read()
    head_end = src.index("<body")
    head, rest = src[:head_end], src[head_end:]
    a = rest.index('<main'); b = rest.index("</main>") + len("</main>")
    pre, post = rest[:a], rest[b:]
    url, alt = BASE + c["route"], BASE + c["alt_route"]
    other = "en" if c["lang"] == "fr" else "fr"
    head = re.sub(r'<link href="/assets/partners\.[0-9a-f]+\.css" rel="stylesheet"/>', "", head)
    head = re.sub(r"<title>.*?</title>", f"<title>{esc(c['title'])}</title>", head, flags=re.S)
    head = re.sub(r'<meta content="[^"]*" name="description"/>', f'<meta content="{esc(c["desc"])}" name="description"/>', head)
    head = re.sub(r'<link href="[^"]*" rel="canonical"/>', f'<link href="{url}" rel="canonical"/>', head)
    head = re.sub(r'(<link href="[^"]*" hreflang="[^"]*" rel="alternate"/>)+',
                  f'<link href="{alt}" hreflang="{other}" rel="alternate"/><link href="{url}" hreflang="{c["lang"]}" rel="alternate"/><link href="{BASE}/fr/tarifs" hreflang="x-default" rel="alternate"/>', head, count=1)
    head = re.sub(r'<meta content="[^"]*" property="og:title"/>', f'<meta content="{esc(c["title"])}" property="og:title"/>', head)
    head = re.sub(r'<meta content="[^"]*" property="og:description"/>', f'<meta content="{esc(c["desc"])}" property="og:description"/>', head)
    head = re.sub(r'<meta content="[^"]*" property="og:url"/>', f'<meta content="{url}" property="og:url"/>', head)
    head = re.sub(r'<meta content="[^"]*" property="og:image:alt"/>', f'<meta content="{esc(c["ogalt"])}" property="og:image:alt"/>', head)
    head = re.sub(r'<meta content="[^"]*" property="og:image"/>', f'<meta content="{c["og"]}" property="og:image"/>', head)
    head = re.sub(r'<meta content="[^"]*" name="twitter:image"/>', f'<meta content="{c["og"]}" name="twitter:image"/>', head)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>', lambda m: ld(c), head, count=1, flags=re.S)
    head = re.sub(r'<script type="application/ld\+json">.*?</script>\s*', "", head.replace(ld(c), "\0", 1), flags=re.S).replace("\0", ld(c))
    pre = re.sub(r'data-page="[^"]*"', f'data-page="{c["page"]}"', pre, count=1)
    pre = re.sub(r'(<a class="lang"[^>]*href=")[^"]*(")', lambda m: m.group(1) + c["alt_file"] + m.group(2), pre, count=1)
    pre = pre.replace(' aria-current="page"', "")
    html = head + pre + main_html(c) + post
    path = os.path.join(ROOT, c["out"])
    old = open(path, encoding="utf8").read() if os.path.exists(path) else None
    if old != html:
        open(path, "w", encoding="utf8").write(html)
    return old != html


def sitemap():
    """Ajoute les deux URL au sitemap (idempotent)."""
    path = os.path.join(ROOT, "sitemap.xml"); sm = open(path, encoding="utf8").read(); add = ""
    fr, en = BASE + PAGES["fr"]["route"], BASE + PAGES["en"]["route"]
    for loc in (en, fr):
        if f"<loc>{loc}</loc>" in sm: continue
        add += (f'<url><loc>{loc}</loc><lastmod>2026-12-12</lastmod><xhtml:link rel="alternate" hreflang="en" href="{en}"/>'
                f'<xhtml:link rel="alternate" hreflang="fr" href="{fr}"/></url>\n')
    if add:
        open(path, "w", encoding="utf8").write(sm.replace("</urlset>", add + "</urlset>"))
    return bool(add)


if __name__ == "__main__":
    for k, c in PAGES.items():
        print(c["out"], "écrite" if build(c) else "inchangée")
    print("sitemap", "mis à jour" if sitemap() else "inchangé")
