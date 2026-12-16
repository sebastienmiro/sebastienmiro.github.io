# Charte éditoriale

Règles d'écriture du blog et des publications LinkedIn qui l'accompagnent. Elles s'appliquent à tout le contenu, qu'il soit rédigé à la main ou par un agent.

La liste des formulations interdites est dans [liste-noire.yml](liste-noire.yml). Le script [lint.py](lint.py) la vérifie automatiquement.

## 1. Lecteurs et sujets

Le blog s'adresse aux administrateurs, architectes et responsables sécurité qui travaillent sur des environnements Microsoft. Il traite de la sécurité de l'information sous l'angle de l'identité.

Sujets principaux :

- Microsoft Entra : ID, ID Protection, accès conditionnel, PIM, identités d'applications, Agent ID ;
- Microsoft Defender : XDR, for Identity, for Endpoint, for Cloud Apps ;
- Global Secure Access : Internet Access, Private Access ;
- gouvernance des identités et des accès.

On choisit en priorité les sujets peu ou pas traités en français, en particulier les nouveautés récentes et les fonctions mal documentées.

## 2. Exactitude

- Chaque affirmation technique s'appuie sur une source primaire : Microsoft Learn, blogs produit Microsoft, documentation d'API. Les sources sont listées en fin d'article.
- On précise le statut d'une fonction (préversion ou disponibilité générale) et la licence nécessaire.
- Un paramètre, un menu ou une commande qu'on n'a pas pu vérifier n'est pas publié.
- Les scripts sont relus ligne par ligne. Les scripts d'audit fonctionnent en lecture seule et indiquent les permissions Graph nécessaires.

## 3. Écriture

### Méthode

Un article s'écrit en français à partir d'un plan en français. On ne traduit pas une source anglaise paragraphe par paragraphe : on en tire les faits, puis on rédige.

### Style

- Phrases courtes, une idée par phrase.
- Ton factuel et mesuré. On décrit, on ne cherche pas à convaincre.
- Ton impersonnel : « on », infinitifs, phrases à l'indicatif. Pas de tutoiement ni de vouvoiement dans les articles.
- « Je » est accepté pour un retour terrain ou une recommandation personnelle (« l'ordre que je recommande »).
- Pas d'effet de style : pas d'accroche, pas de phrase-choc, pas de formule de conclusion, pas de question rhétorique, pas d'énumération en trois temps pour le rythme.
- Pas de dramatisation : on écrit « ces secrets sont rarement inventoriés », pas « des secrets que personne ne suit ».

### Vocabulaire

- Les termes techniques que les praticiens emploient en anglais restent en anglais : client secret, service principal, app registration, managed identity, token, tenant.
- On ne traduit pas mot à mot un terme technique quand la traduction n'est pas en usage (« secret client » : non).
- « Credentials » s'écrit « identifiants » dans le texte. Les noms de propriétés, d'opérations et de détections restent tels quels (`passwordCredentials`, *Leaked credentials*).
- Les éléments d'interface sont écrits en italique, tels qu'ils apparaissent dans le portail en anglais : *Register security information*.
- Les tournures calquées sur l'anglais sont interdites (voir la liste noire).

## 4. Titres

- Un titre décrit le contenu : « Auditer les secrets et certificats des applications Entra ID ».
- Pas d'accroche, pas de jeu de mots, pas de question, pas de structure symétrique (« ce que ça couvre, et ce que ça couvre mal »).
- Majuscule au premier mot seulement, et aux noms propres.
- Les intertitres suivent les mêmes règles.

## 5. Structure d'un article

1. **Introduction** en deux paragraphes au plus : le contexte, puis ce que couvre l'article.
2. **Corps** organisé en étapes ou en sections, avec des tableaux pour les comparaisons et du code testable.
3. **En résumé** : une liste de quatre ou cinq points, sans formule de conclusion.
4. **Sources**.

Une conclusion relie les points abordés. Elle ne cherche pas à convaincre ni à « vendre » une idée.

## 6. Métadonnées

### Catégories

Elles décrivent l'intention de l'article. Deux au maximum, parmi :

- `analyse` : lecture technique ou point de vue de RSSI ;
- `gouvernance` : politiques, contrôles, cadres de référence ;
- `technique` : mécanismes, mise en œuvre, fonctionnement interne ;
- `outils` : scripts, automatisation, audits.

### Tags

Ils décrivent le sujet technique : minuscules, sans accents, en kebab-case, 5 à 8 par article, sans synonymes redondants. Exemples : `entra-id`, `conditional-access`, `mfa`, `tokens`, `passkeys`.

### Séries

Une série correspond à un objectif clair. Son nom est stable et l'ordre est donné par `series_order` (000, 010, 020…).

### Scope et platform

- `scope` : 2 à 5 éléments courts, en vocabulaire naturel, qui apparaissent dans l'article.
- `platform` : une seule valeur parmi `Microsoft Entra ID`, `Microsoft 365`, `Azure`, `Multi-platform`, `Vendor-agnostic`.

### Date

La date d'un article est sa date réelle de publication. Un article programmé porte une date future.

## 7. Images

- Une image doit aider à comprendre : interface, schéma, parcours.
- Pas de métaphore visuelle gratuite.
- Chaque image a une légende sobre.
- Les vignettes et les carrousels sont produits avec le gabarit de `_social/templates/`.

## 8. LinkedIn

Le post oriente vers l'article. Il ne le résume pas et ne le défend pas.

### Post

- Deux paragraphes courts et factuels, repris de l'introduction de l'article.
- La liste de ce que contient l'article ou le carrousel.
- Le lien vers l'article.
- Trois ou quatre hashtags.
- Pas d'accroche, pas d'emoji, pas d'appel à commenter ou à partager.
- Le post est publié après la mise en ligne de l'article.

### Carrousel

- 7 à 10 slides au format 1080 × 1350, une idée par slide.
- Couverture avec le titre de l'article. Dernière slide avec le lien.
- Titres de slides descriptifs, soumis aux mêmes règles que les titres d'articles.
- Titre du document LinkedIn : 58 caractères au maximum.

## 9. Relecture

Avant publication :

1. Lancer `python _editorial/lint.py <fichiers>` et corriger tous les points bloquants. Chaque avertissement est vérifié à la main.
2. Relire en cherchant ce que le script ne voit pas : titres symétriques, énumérations rythmées, phrases qui sonnent comme une traduction.
3. Vérifier chaque affirmation technique par rapport à sa source.
4. Construire le site avec les articles futurs (`bundle exec jekyll build --future`) pour contrôler les liens `post_url`.

Chaque formulation refusée à la relecture est ajoutée à la liste noire.
