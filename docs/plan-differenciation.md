# Plan de différenciation : référence MCPS et premier document à télécharger

Statut : proposition, rien n'est publié. Chaque point marqué « à valider » attend la décision du propriétaire.
Règles tenues : aucun chiffre, client, résultat ni témoignage inventé ; aucun détail d'implémentation de MCPS au-delà de ce que la page Système d'intelligence expose déjà ; aucun symbole de marque déposée ; noms d'offres et prix inchangés.

## 1. Page de référence MCPS

### Constat
La page `/fr/systeme-intelligence` et `/en/intelligence-system` existe et décrit déjà le cycle en sept temps et les six étapes. Il ne manque pas de contenu, il manque de **citabilité** : une définition courte qu'un moteur de recherche, un assistant IA ou un journaliste peut reprendre telle quelle.

### Ce que j'ajouterais (sans rien révéler de plus)
1. **Une définition d'une phrase en tête de page**, identique partout où MCPS est cité :
   - FR : « MCPS (MAIORIS Creative Performance System) est la méthode qui structure chaque mission de MAIORIS : elle relie intelligence créative, stratégie, systèmes, IA et mesure en un seul cycle. »
   - EN : à valider avec la formulation anglaise déjà en ligne.
2. **Un bloc « En bref »** de quatre lignes : à qui s'adresse MCPS, ce qu'il produit, ce qu'il n'est pas (pas un service du catalogue), comment il est conduit (sept temps, trois points de décision humains).
3. **Les données structurées** : une définition de type `DefinedTerm` rattachée à l'organisation, avec le nom exact. Pas de `FAQPage` ni d'`Review`.
4. **Une graphie unique** « MCPS (MAIORIS Creative Performance System) » à la première occurrence, puis « MCPS », sur tout le site, LinkedIn et les articles. Je peux ajouter un contrôle dans `tools/qa.py` pour refuser « MAIORIS CPS » et variantes.
5. **Des liens internes** depuis chaque article Insights et chaque offre vers cette page, avec un texte d'ancre constant « MCPS ».

### À ne pas faire
- Détailler les critères, les grilles de notation, les seuils ou les livrables internes. Ce sont des éléments propriétaires.
- Présenter MCPS comme une norme ou une certification.

## 2. Premier document à télécharger

### Proposition : « Le cadre MCPS en une page » (PDF, FR et EN)
Un document de 2 à 4 pages qui ne reprend **que** ce que la page Système d'intelligence expose publiquement, mis en forme pour être partagé :
- Page 1 : la définition, le cycle en sept temps (Observer, Diagnostiquer, Prioriser, Concevoir, Gouverner, Exécuter, Mesurer et améliorer) et les trois points de décision humains.
- Page 2 : les six étapes avec, pour chacune, la finalité, la question stratégique et le résultat attendu (déjà publics).
- Page 3 : « Cinq questions à vous poser avant d'ajouter des ressources », tirées de l'article Insights « Cinq signaux que la production a dépassé l'organisation ».
- Dernière page : comment MAIORIS intervient (liens vers Creative Audit, sans prix modifié) et contact.

### Alternative ou second document : guide « Gouvernance créative : qui décide quoi »
Reprend l'article du 2 décembre 2026 avec un modèle à remplir : trois décisions, qui propose, qui décide, sur quels critères, où c'est consigné. Utile, partageable, sans révéler de méthode propriétaire.

### Accès
Deux options, à valider :
- **Libre** : lien direct, plus de partage et de liens entrants.
- **Contre e-mail** : inscription à la lettre MAIORIS Insights, avec consentement explicite non pré-coché (le formulaire existe déjà). Plus de contacts qualifiés, moins de diffusion.
Recommandation : accès libre pour le cadre en une page (citabilité), accès contre e-mail pour un futur guide plus long.

### Réalisation technique
- PDF généré par le dépôt, comme les autres documents du site, à partir d'un fichier source versionné, pour que les textes FR et EN restent synchronisés.
- Page de destination dédiée avec titre, description, données structurées de type `CreativeWork`, et lien depuis la page MCPS, les Insights et le pied de page.
- Événement de suivi de téléchargement, sans donnée personnelle.

## 3. Décisions attendues

| # | Décision | Recommandation |
|---|---|---|
| 1 | Valider la définition d'une phrase FR et EN | Reprendre la phrase déjà en ligne |
| 2 | Choisir le premier document | Cadre MCPS en une page |
| 3 | Accès libre ou contre e-mail | Libre pour le cadre |
| 4 | Fournir ou valider le visuel du PDF | Charte actuelle (bleu #243AFF, marine #0B1650, Geist) |
| 5 | Confirmer que rien de plus que le contenu public n'y figure | Oui |

## 4. Ce qui ne dépend pas du site
La différenciation passe aussi par des signaux extérieurs que seul le propriétaire peut créer : page LinkedIn de l'entreprise, fiche Google Business, liens depuis des sites reconnus, références avec accord écrit du client. Voir `docs/seo-report.md`.
