# Back-office de maioris.net : composition cible

Décisions du propriétaire (12 décembre 2026) :
- **Un seul utilisateur** pour l'instant (le propriétaire). Les rôles multiples viendront après.
- **Facturation intégrée** au back-office (pas d'outil externe).
- **Toutes les réponses** aux formulaires et aux autodiagnostics partent **depuis le back-office**.
- Le back-office vit dans un **dépôt séparé** (`maioris-app`, https://app.maioris.net). Ce document sert de cahier des charges pour ce dépôt. Le site vitrine (ce dépôt) n'en reste que l'émetteur de demandes.

## Constat sur l'existant (lu le 12 décembre 2026)

Le dépôt `maioris-app` contient deux choses différentes, et il faut en garder une seule.

| Où | Quoi | État |
|---|---|---|
| Branche `claude/vibrant-dijkstra-7678ue` | Application Next.js + Supabase (RLS) : connexion, tableau de bord, organisations, demandes en 9 étapes, 5 offres, missions, 10 bibliothèques d'instruments CPS, manuels, audit. Feuille de route en 6 phases. | Plus avancée, c'est la base à garder. |
| Branches `main` et `app-skeleton` | Squelette Cloudflare Worker + D1 (réception, clients, missions, tâches), écrit par l'assistant en supposant le dépôt vide. | Redondant. À archiver, pas à déployer. |

Le README de l'application Next.js déclare **non implémentés** : CRM contacts et opportunités, finance, portail client, Deliverable Factory, agents IA. La facturation et la messagerie demandées sont donc dans la phase 2 et la phase 6 de sa propre feuille de route : il faut les avancer.

## Composition du back-office complet

| # | Module | Contenu | Existe dans l'app Next.js ? |
|---|---|---|---|
| 1 | **Réception unique** | Toutes les demandes du site (contact, autodiagnostic, Partners, lettre) et les saisies manuelles. Statut, responsable, notes, alerte e-mail à chaque demande et rappel si pas de réponse sous 48 h. | Demandes : oui. Alimentation par le site : **non** |
| 2 | **Messagerie sortante** | Réponse à une demande depuis la fiche, via Resend, avec modèles (accusé, suite d'autodiagnostic, proposition). Historique des messages envoyés et reçus par demande. | **Non** |
| 3 | **Contacts et organisations** | Fiche par organisation et par personne, marché Direct ou Partners, historique, consentements, doublons repérés par e-mail. | Organisations : oui. Contacts : **non** |
| 4 | **Opportunités et propositions** | Pipeline (qualifiée, proposition envoyée, signée, perdue), propositions et contrats liés. | **Non** (phase 2) |
| 5 | **Missions et tâches** | Mission par offre, jalons, tâches avec échéances, modèles par offre. | Missions : oui. Tâches et jalons : **non** |
| 6 | **Facturation intégrée** | Devis, factures, avoirs, paiements, en FCFA entiers. Numérotation continue (MAI-AAAA-0001), prix de référence repris de la source des offres, statuts (brouillon, envoyée, payée partiellement, payée, en retard), PDF, envoi par la messagerie, relances. | **Non** (phase 6) |
| 7 | **Documents** | Rapports d'autodiagnostic, propositions, livrables, avec versions et lien privé à durée limitée. | Modèles de livrables : consultables. Stockage : **non** |
| 8 | **Instruments CPS** | Exécution des instruments par mission, revue et validation humaine. | Oui |
| 9 | **Lettre d'information** | Abonnés avec consentement daté, désinscriptions, envoi mensuel. | **Non** |
| 10 | **Partners** | Suivi des candidatures d'agences, accord signé, clauses de protection (D8 à trancher). | **Non** |
| 11 | **Conformité RGPD** | Registre des consentements, durées de conservation avec purge, accès et effacement sur demande, journal d'audit consultable. | Journal d'audit : oui. Le reste : **non** |
| 12 | **Tableau de bord** | Chiffres réels uniquement : demandes en attente, réponses en retard, missions en retard, factures impayées, encaissements du mois. | Oui (KPI réels), à étendre |
| 13 | **Sécurité et sauvegarde** | Accès protégé (Cloudflare Access devant `app.maioris.net`), export régulier de la base, rôles à ajouter plus tard. | Rôles et RLS : oui |

## Ordre recommandé

1. **Alimentation par le site + messagerie sortante** (modules 1 et 2) : sans eux, le choix « toutes les réponses depuis le back-office » ne tient pas.
2. **Contacts, tâches et jalons** (3 et 5).
3. **Facturation** (6) : devis et factures, puis paiements et relances.
4. **Documents, RGPD, lettre** (7, 11, 9).
5. **Opportunités et Partners** (4 et 10).

## Contrat d'échange site vers back-office

Aujourd'hui, les fonctions du site (`site/functions/api/contact.js`, `diagnostic.js`, `partners.js`, `subscribe.js`) envoient un e-mail par Resend et, pour l'autodiagnostic, enregistrent dans la base D1 du site. À mettre en place :

- **Envoi** : à chaque soumission réussie, le site appelle `POST https://app.maioris.net/api/ingest` avec `CF-Access-Client-Id` et `CF-Access-Client-Secret` (jeton de service Cloudflare Access, stocké comme secret du site, jamais dans le code).
- **Corps JSON** : `source` (`contact`, `diagnostic`, `partners`, `subscribe`), `external_id` (identifiant unique de la soumission, pour l'idempotence), `lang` (`fr` ou `en`), `name`, `email`, `org`, `message`, `payload` (objet libre : réponses du diagnostic, équipe, pays, consentement et sa date).
- **Réponse** : 201 si créé, 200 si doublon. Le site ignore l'échec : la soumission du visiteur ne doit jamais échouer à cause du back-office, et l'e-mail actuel reste en secours tant que le back-office n'est pas en service.
- **À conserver côté site** : l'accusé de réception automatique et le rapport immédiat de l'autodiagnostic (le visiteur les attend). Les réponses de suite, elles, partent du back-office.

## Points encore ouverts

- **Dépôt** : décider quelle base reste (recommandé : l'application Next.js) et archiver le squelette `main`.
- **Branche par défaut** : elle n'a pas encore été changée sur GitHub.
- **Tarifs Partners** : proposition en attente de validation finale (voir `docs/decisions.md`).
- **D8** : clauses de protection de l'agence partenaire, avant publication.
