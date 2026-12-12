# Prompt à coller dans le dépôt `maioris-app` (session Claude Code)

Colle tout ce qui suit, tel quel, comme premier message de la session ouverte sur le dépôt `maioris-app`.

---

Tu travailles sur MAIORIS APP (https://app.maioris.net), le back-office privé de MAIORIS Group, cabinet de leadership créatif basé à Abidjan. Le site vitrine https://maioris.net vit dans un autre dépôt (`maioris-website`) et n'est que l'émetteur de demandes. Il n'y a **qu'un seul utilisateur**, le propriétaire. Réponds et écris en français.

## 1. Avant toute chose : lis et ne casse rien
- Lis `README.md`, `CLAUDE.md`, `AGENTS.md` et tout `docs/` (ROADMAP, ARCHITECTURE, DATABASE, SECURITY, DECISIONS, DESIGN_SYSTEM). Respecte les conventions existantes : pages serveur sous RLS, écritures dans `actions.ts` validées par Zod, `src/lib/workflow.ts`, jetons de design.
- La base de code à faire évoluer est l'application **Next.js + Supabase** (branche `claude/vibrant-dijkstra-7678ue`). Les branches `main` et `app-skeleton` contiennent un ancien squelette Cloudflare Worker + D1, **redondant**. Ne le déploie pas, ne le fusionne pas, ne le réutilise pas. Propose au propriétaire, sans l'exécuter, de faire de la branche Next.js la branche par défaut et d'archiver l'ancien squelette.
- Travaille sur une branche par chantier et ouvre une pull request par chantier. **Ne fusionne rien, ne déploie rien, ne cherche jamais d'identifiants** : le propriétaire fusionne et déploie.

## 2. Décisions déjà prises par le propriétaire
- Utilisateur unique pour l'instant. Garde le modèle de rôles existant, ne construis pas d'écran de gestion d'équipe.
- **Facturation intégrée** à l'application : pas d'outil externe.
- **Toutes les réponses** aux formulaires du site et aux autodiagnostics partent **depuis le back-office**. Le site garde seulement l'accusé de réception automatique et le rapport immédiat de l'autodiagnostic.
- Devise : FCFA (XOF), montants en **entiers**, jamais de décimales. Formats français : 1 200 000 FCFA.
- Les prix de référence des offres sont publiés sur le site : Creative Audit 750 000 FCFA (7 à 10 jours ouvrés), Creative Direction à partir de 1 200 000, Campaign Architect à partir de 2 500 000, Fractional Creative Leadership et Enterprise Creative Intelligence sur demande ou sur proposition. Offres Partners : Agency Creative Audit 800 000 (10 à 15 jours), Creative Operating System 2 300 000 (4 à 6 semaines), AI Creative Transformation 1 650 000 (3 à 5 semaines), Fractional Creative Leadership 1 000 000 par mois (engagement initial de 3 mois). Ne les modifie pas : lis-les depuis une source unique dans la base (table `offers` ou équivalent), jamais en dur dans l'interface.

## 3. Chantiers, dans cet ordre (une PR chacun)

### Chantier 1 : arrivée des demandes du site
- Route `POST /api/ingest` (Route Handler Next.js) réservée à un **jeton de service Cloudflare Access** : vérifie le JWT Access (en-tête `Cf-Access-Jwt-Assertion`, clés publiques de l'équipe, audience de l'application) et accepte uniquement l'identifiant de jeton déclaré dans une variable d'environnement. Sans configuration : refuse tout (503). Jamais de CORS.
- Corps JSON : `source` (`contact`, `diagnostic`, `partners`, `subscribe`), `external_id` (unique par soumission, idempotence : un doublon renvoie 200 sans créer), `lang` (`fr` ou `en`), `name`, `email`, `org`, `message`, `payload` (objet libre, 8 000 caractères maximum après sérialisation). Valide avec Zod, tronque, refuse tout champ inconnu dans le niveau supérieur. Le dépôt ne choisit ni le statut ni le client.
- Crée la demande dans le module Demandes existant (cycle de vie en 9 étapes), journalise l'entrée dans l'audit, et envoie au propriétaire une alerte e-mail (Resend). Rappel automatique si une demande reste sans réponse plus de 48 heures ouvrées.
- Écris la spécification d'interface dans `docs/INGEST.md` pour que le dépôt du site puisse l'appeler.

### Chantier 2 : messagerie sortante
- Depuis la fiche d'une demande : rédiger et envoyer une réponse via l'API Resend (clé en secret d'environnement, expéditeur vérifié en variable). Adresse de réponse = celle du propriétaire.
- Modèles de message (accusé, suite d'autodiagnostic, proposition de rendez-vous, envoi de proposition) en français et en anglais selon la langue de la demande. Variables de fusion : nom, organisation, offre, lien de rendez-vous.
- Historique par demande : messages envoyés (statut, date, identifiant du fournisseur) et notes. Échec d'envoi visible et réessayable. Texte brut et HTML simple, jamais de HTML saisi par l'utilisateur non échappé.
- Chaque demande qui reçoit une première réponse passe automatiquement à l'étape suivante du cycle de vie.

### Chantier 3 : contacts, organisations, tâches, jalons
- Contacts rattachés aux organisations (une organisation a plusieurs personnes), marché Direct ou Partners, consentement avec date et texte accepté. Repère les doublons par e-mail normalisé.
- Tâches et jalons par mission, échéances, retards signalés, modèles de tâches par offre.
- Conversion d'une demande en organisation, contact et mission en un clic.

### Chantier 4 : facturation intégrée
- Tables : devis, factures, avoirs, lignes, paiements, séquences de numérotation. Numérotation continue et sans trou par année et par type (`DEV-2026-0001`, `FAC-2026-0001`, `AVO-2026-0001`), attribuée à l'émission seulement, jamais à un brouillon.
- Statuts : brouillon, envoyé, accepté ou refusé (devis) ; brouillon, envoyée, partiellement payée, payée, en retard, annulée (facture). Une facture émise est **immuable** : toute correction passe par un avoir.
- Lignes pré-remplies depuis les offres, montants entiers en FCFA, remise éventuelle, taxes configurables dans les paramètres (ne suppose aucun taux : demande-le au propriétaire et laisse le champ à renseigner).
- Paiements enregistrés manuellement (date, montant, mode, référence), solde calculé, relances automatiques par e-mail avec gabarits.
- Document PDF généré côté serveur, mentions légales et coordonnées bancaires prises dans les paramètres (ne les invente pas), envoi par la messagerie du chantier 2, lien de téléchargement privé à durée limitée.
- Tableau de bord : encaissements du mois, factures impayées, devis en attente. Chiffres réels uniquement.

### Chantier 5 : documents, conformité, lettre d'information
- Documents (rapports, propositions, livrables) dans le stockage Supabase privé, versions, lien signé à durée limitée.
- RGPD : registre des consentements, durée de conservation par type de donnée avec purge programmée, export des données d'une personne, effacement sur demande avec journalisation. Journal d'audit consultable (qui, quoi, quand).
- Lettre d'information : abonnés avec consentement daté, désinscription, envoi mensuel par Resend.

### Chantier 6 : Partners et opportunités
- Pipeline des opportunités (qualifiée, proposition envoyée, signée, perdue) et suivi des candidatures d'agences Partners. **Ne rédige aucune clause contractuelle** : les clauses de protection de l'agence sont une décision en attente du propriétaire.

## 4. Règles non négociables
- **Rien d'inventé** : aucune donnée de démonstration présentée comme réelle, aucun client, chiffre, taux, mention légale ou coordonnée bancaire fictifs. Si une information manque, laisse le champ vide ou pose la question.
- **Sécurité** : RLS sur chaque table, aucune clé de service côté navigateur, secrets uniquement en variables d'environnement, jamais dans le code ni dans les journaux. Entrées validées côté serveur, sorties échappées, en-têtes de sécurité stricts, `noindex` partout. Toute lecture de fiche personnelle et toute suppression sont journalisées.
- **Données personnelles** : minimales, supprimables, avec base légale et durée de conservation. Ne les envoie à aucun service tiers hors Resend et Supabase.
- **Qualité** : tests automatiques pour chaque règle métier (numérotation sans trou, immuabilité d'une facture émise, idempotence de l'arrivée des demandes, calcul des soldes), lint et vérification de types propres avant chaque PR. Vérifie l'interface à l'écran sur ordinateur et mobile avant de déclarer terminé.
- **Style** : interface en français, sobre, cohérente avec le système de design existant. Pas de tiret long ni de tiret d'incise dans les textes visibles, pas de symbole ™.
- **Honnêteté** : à la fin de chaque chantier, indique ce qui est fait et vérifié, ce qui ne l'est pas, et ce que le propriétaire doit faire de son côté (variables d'environnement, domaine d'expédition Resend, jeton de service Access). N'affirme jamais qu'une chose est déployée ou fonctionne en production sans l'avoir vérifié.

## 5. Première action
Commence par lire les documents listés en section 1, puis réponds par un plan court : l'état réel de l'application, les écarts avec ce prompt, et le détail du chantier 1. Attends mon accord avant d'écrire du code.
