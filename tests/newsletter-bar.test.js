const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const SITE = path.join(__dirname, "../site");
const walk = (d) => fs.readdirSync(d, { withFileTypes: true }).flatMap((e) => e.isDirectory() ? (["admin", "editorial-shell", "assets", "functions"].includes(e.name) ? [] : walk(path.join(d, e.name))) : e.name.endsWith(".html") ? [path.join(d, e.name)] : []);
const PAGES = [...walk(path.join(SITE, "fr")), ...walk(path.join(SITE, "en"))];
const SKIP = ["contact.html", "partners.html", "partenaires.html", "creative-operations-intelligence", "creative-maturity-assessment", "brand-consistency-review", "brief-check", "evaluer-votre-brief", "self-assessment", "autodiagnostic", "privacy.html", "confidentialite.html", "how-engagement-works", "comment-se-deroule-une-mission"];

test("barre de lettre : présente sur les pages de contenu, absente des pages de formulaire, d'outil et des pages qui ont déjà le formulaire", () => {
  let withBar = 0;
  for (const f of PAGES) {
    const t = fs.readFileSync(f, "utf8"), rel = path.relative(SITE, f);
    const has = t.includes('class="nlb"'), already = t.includes('<form class="nl-form" data-lang'), skip = SKIP.some((s) => rel.includes(s));
    if (skip) assert.ok(!has, rel + " : ne doit pas avoir la barre"); else if (already && !has) { /* formulaire de la page Analyses */ } else { assert.ok(has, rel + " : barre attendue"); withBar++; }
    assert.ok((t.match(/id="nl-email"/g) || []).length <= 1, rel + " : identifiant de champ unique");
  }
  assert.ok(withBar >= 30, "nombre de pages : " + withBar);
});
test("barre de lettre : consentement explicite non pré-coché, piège anti-robot caché, lien de confidentialité, texte et messages dans la langue de la page", () => {
  for (const [f, lang, priv, btn] of [["en/index.html", "en", "privacy.html", "Subscribe"], ["fr/index.html", "fr", "confidentialite.html", "S'abonner"], ["en/advisory/claas.html", "en", "../privacy.html", "Subscribe"], ["fr/accompagnement/claas.html", "fr", "../confidentialite.html", "S'abonner"]]) {
    const t = fs.readFileSync(path.join(SITE, f), "utf8"), b = t.match(/<!--nlbar-->[\s\S]*?<!--\/nlbar-->/)[0];
    assert.ok(b.includes(`data-lang="${lang}"`));
    assert.ok(/<input name="consent" required="" type="checkbox"\/>/.test(b) && !/checked/.test(b), "consentement non pré-coché");
    assert.ok(/class="nl-hp"[^>]*aria-hidden="true"|aria-hidden="true"[^>]*class="nl-hp"/.test(b) && b.includes('name="website"') && b.includes('tabindex="-1"'));
    assert.ok(b.includes(`href="${priv}"`), f + " : politique de confidentialité");
    assert.ok(b.includes(btn.replace(/'/g, "&#x27;")) || b.includes(btn), "bouton");
    assert.ok(/<label class="sr" for="nl-email">/.test(b), "libellé accessible du champ");
    assert.ok(t.includes("/assets/newsletter.js"), "script d'envoi");
    assert.ok(!/™/.test(b));
    assert.ok(/class="nlb-chip" hidden=""/.test(b) && b.includes('href="#nlb-t"') && /class="nlb-chip-x"/.test(b), f + " : rappel mobile masquable");
    assert.ok(!/class="nlb" data-reveal/.test(b), f + " : la barre ne dépend pas d'une animation d'apparition");
  }
});
