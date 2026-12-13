/**
 * MAIORIS.NET : textes de consentement de la lettre d'information.
 *
 * Le consentement enregistré dans l'application doit être le texte que la personne a réellement vu et coché.
 * Le formulaire envoie le libellé affiché ; le serveur ne l'accepte que s'il est identique (espaces mis à part)
 * à l'un des textes ci-dessous. Un texte inconnu, modifié ou d'une autre langue est ignoré : la personne est alors
 * enregistrée comme simple demande, jamais comme abonnée à la liste d'envoi de l'application.
 *
 * Ces textes doivent rester identiques aux libellés des formulaires : un test parcourt toutes les pages
 * (tests/newsletter-consent.test.js) et échoue dès qu'un libellé n'est plus dans cette liste.
 */
export const NEWSLETTER_CONSENT_TEXTS = {
  fr: [
    // barre d'inscription (tools/build_newsletter_bar.py)
    "J'accepte de recevoir la lettre MAIORIS Insights (une analyse par mois) à cette adresse. Je peux me désinscrire à tout moment. Politique de confidentialité.",
    // page éditoriale (tools/build_editorial_shell.py)
    "J'accepte de recevoir la lettre éditoriale de MAIORIS à cette adresse. Je peux me désinscrire à tout moment. Politique de confidentialité.",
  ],
  en: [
    "I agree to receive the MAIORIS Insights newsletter (one analysis a month) at this address. I can unsubscribe at any time. Privacy policy.",
    "I agree to receive the MAIORIS editorial newsletter at this address. I can unsubscribe at any time. Privacy policy.",
  ],
};

const squash = (s) => String(s ?? "").replace(/\s+/g, " ").trim();

/** Renvoie le texte de référence si le texte reçu lui est identique, sinon null. */
export function resolveConsentText(lang, sent) {
  const wanted = squash(sent);
  if (!wanted) return null;
  const list = NEWSLETTER_CONSENT_TEXTS[lang === "en" ? "en" : "fr"];
  return list.find((t) => t === wanted) ?? null;
}
