# Plan d'implémentation — Recherche, filtre et pagination de la liste des objets

**Fiche** : [fiche.md](fiche.md)
**Statut** : réalisé (rédigé après coup, le 2026-12-11)

Comme la fiche, ce plan a été écrit après l'implémentation. Les étapes ci-dessous sont celles
qui ont été suivies, une par commit sur `main`.

## 1. Rappel du périmètre

- User stories couvertes par ce plan : US-01 (rechercher par titre), US-02 (disponibles
  seulement), US-03 (pagination).
- Hors plan : recherche dans la description, tri, nombre total de résultats, filtre par créneau
  (voir fiche, sections 5 et 8).

## 2. Décisions retenues

Reprises de la fiche :

- Formulaire en `GET`, la recherche et le filtre restent dans l'adresse.
- Case non cochée = pas de filtre.
- 10 objets par page, liens « Précédent » / « Suivant », pas de numéros de pages.

Décisions techniques :

- Aucun changement backend : `GET /items` accepte déjà `q`, `disponible`, `skip` et `limit`.
- `ApiClient.list_items(skip, limit, q, disponible)` n'envoie `q` et `disponible` que s'ils
  sont renseignés.
- La recherche est nettoyée des espaces autour (`strip`) ; vide, elle n'est pas envoyée.
- Page suivante : on demande `PAR_PAGE + 1` objets ; si le onzième revient, il y a une page
  suivante, et on n'en affiche que 10.
- `page` inférieur à 1 est ramené à 1.
- Les liens de pagination sont construits avec `urlencode` à partir de `q`, `disponible` et
  `page`, sans les paramètres vides (`/items` pour la première page sans filtre).

## 3. Étapes

### Étape 1 — Recherche par titre (`dc5bde6`)

- **Objectif** : un champ de recherche filtre la liste par titre.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/items.py`
  - `frontend/app/templates/items/list.html`
  - `frontend/app/static/style.css`
- **Changements** :
  - `list_items` du client API accepte `q`.
  - La page liste lit `q`, le transmet et le réaffiche dans le champ.
  - Formulaire `GET` (classe `recherche`) au-dessus du tableau.
- **Tests à écrire** : pas de tests automatisés du frontend ; recette manuelle (section 6).
- **Critères d'acceptation couverts** : AC-01.1, AC-01.2, AC-01.4
- **Vérification** : `curl "http://localhost:8080/items?q=perc"`

### Étape 2 — Filtre « Disponibles seulement » (`f27b11c`)

- **Objectif** : une case à cocher masque les objets indisponibles.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/items.py`
  - `frontend/app/templates/items/list.html`
  - `frontend/app/static/style.css`
- **Changements** :
  - `list_items` accepte `disponible` (`None` = pas de filtre).
  - Case cochée -> `disponible=true` envoyé à l'API ; non cochée -> rien d'envoyé.
- **Critères d'acceptation couverts** : AC-02.1, AC-02.2, AC-02.3
- **Vérification** : `curl "http://localhost:8080/items?disponible=true"`, la Tente
  (indisponible) n'apparaît pas.

### Étape 3 — Message quand rien ne correspond (`9807214`)

- **Objectif** : distinguer « aucun objet sur le site » de « aucun objet pour cette recherche ».
- **Fichiers touchés** :
  - `frontend/app/templates/items/list.html`
- **Changements** :
  - Si la liste est vide et qu'une recherche ou le filtre est actif : « Aucun objet ne correspond
    à votre recherche », avec un lien vers tous les objets.
- **Critères d'acceptation couverts** : AC-01.3, AC-02.4
- **Vérification** : `curl "http://localhost:8080/items?q=zzzz"`

### Étape 4 — Pagination (`dc923d6`)

- **Objectif** : accéder à tous les objets, 10 par page, en gardant la recherche et le filtre.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/items.py`
  - `frontend/app/templates/items/list.html`
  - `frontend/app/static/style.css`
- **Changements** :
  - `list_items` accepte `skip` ; constante `PAR_PAGE = 10` dans le router.
  - Calcul de `skip`, demande de `PAR_PAGE + 1` objets, liens `lien_precedent` / `lien_suivant`.
  - Message « Cette page est vide » si on dépasse la dernière page.
- **Critères d'acceptation couverts** : AC-03.1 à AC-03.6
- **Vérification** : recette manuelle, étapes 6 à 9.

## 4. Traçabilité critères -> tests

Aucun test automatisé : le frontend n'en a pas, et les paramètres `q` et `disponible` de l'API
ne sont pas testés non plus. Les critères sont vérifiés par la recette de la section 6.

| Critère | Vérification | Étape |
|---|---|---|
| AC-01.1 | recette 2 | 1 |
| AC-01.2 | recette 3 | 1 |
| AC-01.3 | recette 4 | 3 |
| AC-01.4 | recette 5 | 1 |
| AC-02.1 | recette 6 | 2 |
| AC-02.2 | recette 1 | 2 |
| AC-02.3 | recette 7 | 2 |
| AC-02.4 | recette 7 | 3 |
| AC-03.1 | recette 8 | 4 |
| AC-03.2 | recette 8 | 4 |
| AC-03.3 | recette 9 | 4 |
| AC-03.4 | recette 8 | 4 |
| AC-03.5 | recette 10 | 4 |
| AC-03.6 | recette 10 | 4 |

À ajouter côté backend (`backend/tests/test_items.py`), pour que la partie API soit couverte :

- `test_liste_recherche_par_titre_ignore_la_casse`
- `test_liste_filtre_disponible`
- `test_liste_recherche_et_filtre_combines`
- `test_liste_skip_et_limit`

## 5. Migration et retour arrière

- Pas de migration, aucune donnée touchée.
- Retour arrière : revert des quatre commits, la page liste redevient la liste des 20 premiers
  objets.

## 6. Recette manuelle

Jouée avec curl le 2026-12-01, puis rejouée en partie le 2026-12-11 sur la base de dev (7 objets,
dont la Tente indisponible).

1. `docker compose up --build`, ouvrir http://localhost:8080/items : tous les objets, y compris
   la Tente, sans lien de pagination.
2. Rechercher « perc » (puis « PERC ») : les trois perceuses seulement.
3. Valider un champ qui ne contient que des espaces : la liste complète.
4. Rechercher « zzzz » : message « Aucun objet ne correspond à votre recherche » et lien vers
   tous les objets.
5. Rechercher `<script>x` : le texte est réaffiché dans le champ, échappé.
6. Cocher « Disponibles seulement » : la Tente disparaît, le Hamac reste.
7. « tente » avec la case cochée : message « Aucun objet ne correspond ». « perc » avec la case
   cochée : les perceuses.
8. Créer au moins 11 objets : la page 1 en montre 10 avec « Suivant », la page 2 le reste avec
   « Précédent ». Refaire avec une recherche et la case cochée : les liens gardent `q` et
   `disponible`.
9. Avec exactement 10 objets : pas de lien « Suivant ».
10. `/items?page=50` : « Cette page est vide » et lien vers la première page. `/items?page=0` :
    première page.

Constaté pendant la recette du 2026-12-11 (voir fiche, section 6.2) : `/items?page=abc` renvoie
une erreur 422 en JSON, et une recherche « _ » renvoie tous les objets.
