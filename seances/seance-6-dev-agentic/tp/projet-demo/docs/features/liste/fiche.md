# Fiche feature — Recherche, filtre et pagination de la liste des objets

**Statut** : rédigée après l'implémentation
**Auteurs** : Antoine Li
**Date** : 2026-12-11 (feature livrée le 2026-12-01)

Cette fiche a été écrite après coup : la feature a été codée directement sur `main`, sans fiche
ni plan, ce qui ne respecte pas le flow de la séance 6. Elle décrit ce qui a été livré, les choix
faits pendant le développement et ce qu'il reste à faire.

## 1. Le problème

- La liste des objets affiche les 20 premiers objets et rien d'autre : au-delà, les annonces
  ne sont plus accessibles depuis le site.
- Pour trouver un objet précis (une perceuse, une tente), il faut parcourir toute la liste.
- Les objets indisponibles sont mélangés aux autres : on ne voit qu'en ouvrant l'annonce, ou en
  essayant de réserver, que l'objet ne peut pas être emprunté.
- Signal : pas d'enquête, constat fait en utilisant le site pendant la recette de la feature
  avis (comptes et objets de test qui s'accumulent dans la liste).

## 2. L'hypothèse et la métrique

> *Si les visiteurs peuvent chercher un objet par son titre et masquer ceux qui ne sont pas
> disponibles, alors ils trouveront plus vite un objet à emprunter et réserveront plus souvent.*

- **Métrique** : part des visites de la liste suivies de l'ouverture d'une annonce puis d'une
  réservation, avant et après la mise en ligne.
- **Métrique secondaire** : part des recherches sans résultat (montre ce que les étudiants
  cherchent et que personne ne prête).
- Limite : l'application n'enregistre aujourd'hui aucune visite ni recherche, ces métriques ne
  sont donc pas mesurables sans ajouter un suivi.

## 3. Les utilisateurs concernés

- Visiteur, connecté ou non : cherche un objet à emprunter.
- Emprunteur : veut voir tout de suite ce qu'il peut réserver.

## 4. User stories et critères d'acceptation

### US-01 — Rechercher un objet par son titre

En tant que visiteur, je veux chercher un objet par son titre afin de ne pas parcourir toute
la liste.

```text
AC-01.1  Given les objets « Perceuse », « Perceuse recette » et « Tente »
         When  je recherche « perc »
         Then  seules les deux perceuses sont affichées (majuscules et minuscules ignorées)

AC-01.2  Given une recherche qui ne contient que des espaces
         When  je la valide
         Then  la liste complète est affichée, comme sans recherche

AC-01.3  Given aucun objet dont le titre contient « zzzz »
         When  je recherche « zzzz »
         Then  un message indique qu'aucun objet ne correspond, avec un lien vers tous les objets

AC-01.4  Given une recherche « <script>x »
         When  la page de résultats s'affiche
         Then  le texte est réaffiché tel quel dans le champ de recherche, sans être interprété
```

### US-02 — Afficher seulement les objets disponibles

En tant que visiteur, je veux masquer les objets indisponibles afin de ne voir que ce que je
peux réserver.

```text
AC-02.1  Given la « Tente » est indisponible et le « Hamac » disponible
         When  je coche « Disponibles seulement »
         Then  le Hamac est affiché, la Tente ne l'est pas

AC-02.2  Given la case « Disponibles seulement » n'est pas cochée
         When  j'affiche la liste
         Then  tous les objets sont affichés, disponibles ou non

AC-02.3  Given une recherche « perc » et la case cochée
         When  je valide
         Then  seules les perceuses disponibles sont affichées

AC-02.4  Given aucun objet disponible ne correspond à ma recherche
         When  je valide avec la case cochée
         Then  un message indique qu'aucun objet ne correspond
```

### US-03 — Parcourir la liste page par page

En tant que visiteur, je veux parcourir la liste page par page afin d'accéder à tous les
objets, même quand il y en a beaucoup.

```text
AC-03.1  Given 25 objets
         When  j'ouvre la liste
         Then  les 10 premiers sont affichés, avec un lien « Suivant » et sans lien « Précédent »

AC-03.2  Given 25 objets
         When  j'arrive sur la troisième page
         Then  les 5 derniers sont affichés, avec un lien « Précédent » et sans lien « Suivant »

AC-03.3  Given exactement 10 objets
         When  j'ouvre la liste
         Then  aucun lien « Suivant » n'est affiché (pas de page vide derrière)

AC-03.4  Given une recherche « perc » avec la case cochée, sur la page 2
         When  je clique sur « Suivant » ou « Précédent »
         Then  la recherche et le filtre sont conservés

AC-03.5  Given une adresse modifiée à la main avec un numéro de page au-delà de la dernière
         When  j'ouvre cette page
         Then  un message indique que la page est vide, avec un lien vers la première page

AC-03.6  Given une adresse avec un numéro de page à 0 ou négatif
         When  j'ouvre cette page
         Then  la première page est affichée
```

## 5. Hors périmètre

- Recherche dans la description des objets.
- Tri de la liste (par tarif, par date de publication, par note).
- Filtre par tarif ou par disponibilité sur un créneau donné (le filtre ne regarde que le champ
  « disponible » de l'annonce, pas les réservations).
- Nombre total de résultats et numéros de pages.
- Recherche tolérante aux fautes de frappe.
- Note moyenne affichée dans la liste.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Aucun changement, pas de migration. |
| Modèle métier (règles, où elles sont vérifiées) | Aucune règle nouvelle. |
| API (routes, codes de statut) | Rien à ajouter : la liste des items accepte déjà une recherche sur le titre (`ILIKE`), un filtre sur la disponibilité et une pagination par `skip`/`limit` (100 au maximum). |
| Autorisation (qui a le droit de quoi) | Aucun changement, la liste reste publique. |
| Frontend (écrans, formulaires) | Formulaire de recherche sur la page liste, liens de pagination, messages quand rien ne correspond. Le client API transmet les nouveaux paramètres. |
| Prérequis absents de l'existant | Aucun côté code. En revanche, la recherche et le filtre de l'API **n'ont aucun test** dans `backend/tests` (relevé en écrivant cette fiche). |

### 6.2. Risques

- Sécurité : la recherche est passée en paramètre de la requête SQL (pas de concaténation),
  et elle est échappée par Jinja2 à l'affichage (AC-01.4).
- Caractères spéciaux : `%` et `_` ne sont pas échappés avant le `ILIKE`. Chercher « _ »
  renvoie donc tous les objets. Pas de fuite (les objets sont publics), mais le résultat est
  surprenant.
- Longueur : la recherche est limitée à 100 caractères dans le formulaire seulement, l'API
  accepte n'importe quelle longueur.
- Paramètres invalides : une adresse avec `page=abc` ou `disponible=abc` renvoie une erreur
  422 en JSON brut au lieu d'une page du site.
- Performance : un `ILIKE '%...%'` ne peut pas utiliser d'index classique, toute la table est
  parcourue. Sans importance au volume du projet ; sinon un index `pg_trgm`.
- Pagination par décalage : si un objet est publié pendant qu'on passe d'une page à l'autre,
  un objet peut apparaître deux fois ou être sauté. Accepté.

### 6.3. Taille estimée

S : frontend seulement, une page et le client API, sans migration ni nouvelle route.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Méthode du formulaire | `GET` | `POST` | A. La recherche reste dans l'adresse : lien partageable, retour arrière et rechargement sans renvoi de formulaire. |
| Case non cochée | Aucun filtre | Filtre `disponible=false` | A. Sinon décocher la case n'afficherait que les objets indisponibles. |
| Savoir s'il y a une page suivante | Demander un objet de plus que la taille de page | Ajouter le nombre total à l'API | A. Pas de changement côté backend et une seule requête. En contrepartie, pas de nombre total de pages. |
| Type de pagination | Par décalage (`skip`/`limit`) | Par curseur (« après l'objet n ») | A. Déjà disponible dans l'API, suffisant pour le volume. |
| Taille de page | 10 | 20 (valeur par défaut de l'API) | A. La liste tient sur un écran sans défiler. |
| Champs recherchés | Titre | Titre et description | A. C'est ce que l'API sait déjà faire ; la description demanderait un changement backend. |

## 8. MVP et itérations suivantes

- **MVP** (livré) : US-01, US-02, US-03.
- **V2** : tests backend de la recherche et du filtre, échappement de `%` et `_`, page d'erreur
  propre pour un paramètre invalide, recherche dans la description.
- **Plus tard / backlog** : tri, nombre total de résultats, filtre par créneau libre, note
  moyenne dans la liste.

## 9. Questions ouvertes

- Faut-il échapper `%` et `_` dans l'API, ou les laisser comme jokers ?
- Faut-il limiter la longueur de la recherche côté API aussi ?
- Faut-il garder la pagination de la liste à 10 si on y ajoute la note moyenne (lignes plus
  hautes) ?
