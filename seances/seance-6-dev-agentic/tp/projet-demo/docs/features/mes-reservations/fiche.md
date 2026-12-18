# Fiche feature — Mes réservations

**Statut** : validée
**Auteurs** : Antoine Li
**Date** : 2026-12-11

## 1. Le problème

- Pour retrouver ses emprunts, un utilisateur doit se souvenir des annonces concernées et les
  ouvrir une par une : rien ne regroupe ses réservations.
- Un prêteur ne voit pas d'un coup d'œil qui a réservé ses objets ni quels prêts sont à
  clôturer. Des prêts restent « actifs » alors que le matériel est rendu, et l'emprunteur ne
  peut alors pas laisser d'avis.
- Confidentialité : n'importe quel utilisateur connecté peut aujourd'hui obtenir la liste de
  toutes les réservations du site (qui emprunte quel objet, à quelles dates) et ouvrir le
  détail de n'importe quelle réservation à partir de son numéro.
- Signal : dans la base de dev, 2 des 3 réservations encore actives ont une date de fin
  dépassée. Ce sont des données de test, mais c'est exactement le cas du prêt oublié. Le sujet
  du module cite aussi « consulter son historique de prêts » parmi les fonctions attendues.

## 2. L'hypothèse et la métrique

> *Si chaque utilisateur retrouve sur une seule page ses emprunts et les prêts de ses objets,
> avec les actions possibles, alors les prêteurs clôtureront leurs prêts plus vite et les
> emprunteurs laisseront plus d'avis.*

- **Métrique** : part des réservations encore actives dont la date de fin est dépassée de plus
  de 7 jours, mesurée avant la mise en ligne puis un mois après (une requête SQL suffit).
- **Métrique secondaire** : part des prêts terminés qui ont reçu un avis.
- Limite : la date de clôture n'est pas enregistrée, on ne peut donc pas mesurer le délai exact
  entre la fin du prêt et sa clôture, seulement le stock de prêts oubliés à un instant donné.

## 3. Les utilisateurs concernés

- Emprunteur : veut retrouver ses emprunts en cours et passés, annuler, laisser un avis.
- Prêteur (propriétaire d'objets) : veut voir qui a réservé ses objets et clôturer les prêts.
- Un même utilisateur peut être les deux à la fois.
- Autre utilisateur connecté : ne doit voir des réservations des autres que ce qui lui sert à
  choisir un créneau.

## 4. User stories et critères d'acceptation

Jeu de données des exemples : Alice possède le vélo, Carol possède la tente. Bob emprunte.

### US-01 — Voir mes emprunts

En tant qu'emprunteur, je veux voir toutes mes réservations au même endroit afin de suivre mes
emprunts sans rouvrir chaque annonce.

```text
AC-01.1  Given Bob a réservé le vélo d'Alice (active) et la tente de Carol (terminée)
         When  Bob ouvre « Mes réservations »
         Then  la section « Mes emprunts » montre les deux réservations, avec pour chacune
               le titre de l'objet, le nom de son propriétaire, les dates et le statut

AC-01.2  Given Carol a réservé le vélo d'Alice
         When  Bob ouvre « Mes réservations »
         Then  la réservation de Carol n'apparaît nulle part sur sa page

AC-01.3  Given Bob n'a jamais rien réservé
         When  il ouvre « Mes réservations »
         Then  la section « Mes emprunts » indique qu'il n'a aucun emprunt

AC-01.4  Given un visiteur non connecté
         When  il ouvre « Mes réservations »
         Then  il est invité à se connecter, puis ramené sur « Mes réservations » après connexion
```

### US-02 — Voir les prêts de mes objets

En tant que prêteur, je veux voir les réservations faites sur mes objets afin de savoir qui
emprunte quoi et quels prêts clôturer.

```text
AC-02.1  Given le vélo d'Alice est réservé par Bob puis par Carol
         When  Alice ouvre « Mes réservations »
         Then  la section « Prêts de mes objets » montre les deux réservations, avec pour
               chacune le titre de l'objet, le nom de l'emprunteur, les dates et le statut

AC-02.2  Given Alice a aussi réservé la tente de Carol
         When  Alice ouvre « Mes réservations »
         Then  la tente apparaît dans « Mes emprunts » et pas dans « Prêts de mes objets »

AC-02.3  Given Bob a réservé la tente de Carol
         When  Alice ouvre « Mes réservations »
         Then  cette réservation n'apparaît pas dans ses « Prêts de mes objets »

AC-02.4  Given aucun objet d'Alice n'a été réservé
         When  elle ouvre « Mes réservations »
         Then  la section « Prêts de mes objets » indique qu'il n'y a aucun prêt
```

### US-03 — Filtrer par statut

En tant qu'utilisateur, je veux filtrer mes réservations par statut afin de ne voir, par
exemple, que les prêts en cours.

```text
AC-03.1  Given Bob a une réservation active, une annulée et une terminée
         When  il choisit le filtre « en cours »
         Then  seule la réservation active est affichée, dans chaque section concernée

AC-03.2  Given les mêmes réservations
         When  il ne choisit aucun filtre
         Then  les trois réservations sont affichées

AC-03.3  Given les mêmes réservations
         When  le filtre demandé n'existe pas (adresse modifiée à la main)
         Then  la demande est refusée comme invalide et un message l'indique

AC-03.4  Given Bob n'a aucune réservation terminée
         When  il choisit le filtre « terminées »
         Then  un message indique qu'aucune réservation ne correspond au filtre
```

### US-04 — Agir depuis la page

En tant qu'utilisateur, je veux annuler, clôturer ou aller laisser un avis directement depuis
« Mes réservations » afin de ne pas devoir rechercher l'annonce.

```text
AC-04.1  Given une réservation active de Bob sur le vélo d'Alice
         When  Bob l'annule depuis « Mes réservations »
         Then  elle passe au statut « annulée » et Bob reste sur « Mes réservations »
               avec un message de confirmation

AC-04.2  Given la même réservation active
         When  Alice la clôture depuis « Mes réservations »
         Then  elle passe au statut « terminée » et Alice reste sur « Mes réservations »

AC-04.3  Given la même réservation active
         When  Bob regarde ses emprunts
         Then  aucune action « Clôturer » ne lui est proposée (seul le prêteur clôture)

AC-04.4  Given une réservation terminée de Bob, sans avis
         When  Bob regarde ses emprunts
         Then  un lien lui propose de laisser un avis sur l'annonce de l'objet ;
               si l'avis est déjà laissé, la ligne l'indique et aucun lien n'est proposé

AC-04.5  Given une réservation annulée entre-temps (par exemple dans un autre onglet)
         When  Bob ou Alice tente encore de l'annuler ou de la clôturer depuis la page
         Then  l'action est refusée, un message indique que la réservation n'est plus active,
               le statut est inchangé
```

### US-05 — Protéger les réservations des autres

En tant qu'utilisateur, je veux que les autres ne puissent pas savoir ce que j'emprunte afin
de garder mes emprunts privés.

```text
AC-05.1  Given Bob a réservé le vélo d'Alice
         When  Carol demande la liste des réservations sans préciser d'objet
         Then  elle n'obtient que ses propres réservations et celles faites sur ses objets

AC-05.2  Given Bob a réservé le vélo d'Alice
         When  Carol consulte les réservations du vélo pour choisir un créneau
         Then  elle voit les dates et le statut de chaque réservation, mais rien qui permette
               d'identifier Bob

AC-05.3  Given Bob a réservé le vélo d'Alice
         When  Alice ou Bob consulte les réservations du vélo
         Then  ils voient la réservation en entier, emprunteur compris

AC-05.4  Given Bob a réservé le vélo d'Alice
         When  Carol ouvre le détail de cette réservation à partir de son numéro
         Then  la réservation est signalée introuvable, exactement comme un numéro qui
               n'existe pas, et rien n'en est montré

AC-05.5  Given la même réservation
         When  Bob ou Alice ouvre son détail
         Then  la réservation est affichée

AC-05.6  Given aucune réservation avec ce numéro
         When  Bob ouvre son détail
         Then  la réservation est signalée introuvable
```

## 5. Hors périmètre

- Pagination de la page : les 100 réservations les plus pertinentes sont affichées d'un coup
  (maximum déjà imposé par l'API), largement assez pour un étudiant.
- Formulaire d'avis sur la page : on renvoie vers l'annonce, qui l'a déjà.
- Notifications (mail ou alerte) quand un objet est réservé ou une réservation annulée.
- Modification des dates d'une réservation (seule l'annulation existe).
- Masquer l'existence d'une réservation lors d'une annulation ou d'une clôture par un tiers
  (ces actions gardent leur refus actuel, voir section 9).
- Recherche par titre dans « Mes réservations ».
- Export ou calendrier des réservations.
- Historique des changements de statut (date de clôture, date d'annulation).

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Pas de nouvelle table ni de migration. Les colonnes utiles sont déjà indexées : `reservations.borrower_id`, `reservations.item_id`, `items.owner_id`. |
| Modèle métier (règles, où elles sont vérifiées) | Nouvelle règle de visibilité : une réservation est visible en entier par son emprunteur et par le propriétaire de l'objet ; les autres n'en voient que les dates et le statut, et seulement dans la liste d'un objet. À vérifier dans `ReservationService`, comme l'annulation et la clôture. |
| API (routes, codes de statut) | La liste des réservations doit ne renvoyer que celles de l'utilisateur (comme emprunteur ou comme propriétaire), avec un filtre par statut. La liste par objet doit masquer l'emprunteur aux tiers. Le détail doit refuser les tiers. La réponse doit porter de quoi afficher une ligne (titre de l'objet, propriétaire, emprunteur, avis laissé ou non). |
| Autorisation (qui a le droit de quoi) | Liste et détail : plus seulement « être connecté », mais « être l'emprunteur ou le propriétaire ». Changement de comportement de routes existantes : la matrice d'autorisation actuelle attend que Carol puisse lire la réservation de Bob, elle sera à corriger. |
| Frontend (écrans, formulaires) | Nouvelle page « Mes réservations » (deux sections, filtre), lien dans le menu quand on est connecté. Les formulaires d'annulation et de clôture renvoient aujourd'hui vers l'annonce : il faut pouvoir revenir sur la page d'origine. |
| Prérequis absents de l'existant | 1. **Aucune route ne filtre les réservations par utilisateur** (ni comme emprunteur, ni comme propriétaire). 2. **La réponse d'une réservation ne contient que des identifiants** : ni titre de l'objet, ni nom du propriétaire ou de l'emprunteur. 3. **Rien n'indique si une réservation a reçu un avis**, sauf à lire la réputation de chaque objet. 4. Le retour après annulation ou clôture est fixé sur l'annonce. |

### 6.2. Risques

- Sécurité : c'est le cœur de la feature. Oublier un cas (liste globale, liste par objet,
  détail) laisserait la fuite ouverte ; chaque cas a son critère (US-05) et doit avoir son test.
  Le paramètre de redirection après une action ne doit accepter que des chemins locaux, comme
  `suivant` à la connexion.
- Régression : la page d'une annonce utilise la liste par objet pour savoir quels boutons
  afficher. Si l'emprunteur est masqué à tort pour l'emprunteur lui-même, ses boutons
  « Annuler » et son formulaire d'avis disparaissent.
- Données existantes : aucune donnée modifiée, seulement ce qui est renvoyé.
- Performance : charger l'objet, son propriétaire, l'emprunteur et l'avis de chaque ligne peut
  déclencher une requête par ligne ; à charger en une fois (`selectinload`). Volume faible.
- Concurrence : une réservation annulée dans un autre onglet est déjà refusée par le service
  (AC-04.5), rien de nouveau.

### 6.3. Taille estimée

M : pas de migration, mais trois comportements d'API à modifier avec leurs tests, une réponse
enrichie, une page frontend complète et la redirection des actions.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Comment obtenir les deux sections ? | Une seule liste « mes réservations », la section est déduite de mon rôle sur chaque ligne | Deux listes séparées (comme emprunteur / comme propriétaire) | A. Une seule requête et une seule règle de visibilité à tester ; le frontend range chaque ligne selon le propriétaire de l'objet. |
| Masquer l'emprunteur aux tiers | Même réponse, emprunteur vidé pour les tiers | Réponse dédiée « créneaux occupés » (dates et statut seulement) | A. La page de l'annonce garde un seul appel et continue d'afficher ses boutons à l'emprunteur et au prêteur. Risque : oublier un champ à vider ; couvert par un test qui vérifie la réponse complète vue par un tiers. |
| Détail refusé à un tiers | Signalé « introuvable » (ne révèle pas que la réservation existe) | Signalé « pas le droit » (comme l'annulation par un tiers) | A. Les numéros se suivent : répondre « pas le droit » confirmerait qu'une réservation existe à ce numéro. |
| Filtre par statut | Fait par l'API | Fait par le frontend sur la liste complète | A. Le statut est validé à un seul endroit (AC-03.3), et la limite de 100 s'applique après le filtre. |
| Ordre d'affichage | Date de début, la plus récente d'abord | Actives d'abord, puis le reste par date | B. Ce qui demande une action (annuler, clôturer) est en haut : les actives de la plus proche à la plus lointaine, puis l'historique du plus récent au plus ancien. |
| Titre, noms et avis de chaque ligne | Inclus dans la réponse de l'API | Le frontend appelle l'objet et la réputation pour chaque ligne | A. Sinon une page de 20 lignes ferait jusqu'à 40 appels HTTP ; côté API, un chargement groupé évite une requête SQL par ligne. |
| Après une action sur la page | Retour sur « Mes réservations » | Retour sur l'annonce, comme aujourd'hui | A. L'utilisateur reste là où il gérait ses réservations. Le chemin de retour n'accepte que des chemins locaux, comme `suivant` à la connexion. |

## 8. MVP et itérations suivantes

- **MVP** : US-01, US-02, US-03, US-04, US-05.
- **V2** : pagination si l'historique devient long ; formulaire d'avis directement sur la page.
- **Plus tard / backlog** : notifications, modification des dates, historique des changements
  de statut (qui permettrait de mesurer le délai de clôture).

## 9. Questions ouvertes

Tranchées :

- Une seule PR, mais US-05 est la première étape du plan : la page s'appuie sur la liste
  restreinte, et la fuite est corrigée avant d'ajouter de nouvelles informations aux réponses.
- Pas d'e-mail de l'emprunteur pour le prêteur : seulement le nom affiché, comme sur les
  annonces.

Restent ouvertes :

- Annuler ou clôturer la réservation d'un autre renvoie toujours « pas le droit », ce qui
  confirme qu'elle existe. Moins grave que le détail (on n'apprend rien de son contenu) ; à
  aligner dans une feature suivante si besoin. Même chose pour laisser un avis sur la
  réservation d'un autre (relevé à la revue).
- Les avis sont publics et signés : si un objet n'a qu'un prêt terminé et un seul avis, on
  devine encore qui l'a emprunté à ces dates. Limite assumée du choix fait pour la feature avis
  (relevé à la revue).

Non vérifié dans le code :

- Le comportement exact du frontend quand une route de liste renvoie un refus de droits
  (aujourd'hui seuls le 401 et le 503 ont un traitement global).
- Le nombre de requêtes SQL actuellement envoyées pour afficher la page d'une annonce.
