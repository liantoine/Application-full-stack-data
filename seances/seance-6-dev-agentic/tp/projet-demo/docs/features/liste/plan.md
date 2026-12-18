# Plan d'implémentation — Recherche, filtre et pagination de la liste des objets

**Fiche** : [fiche.md](fiche.md)
**Statut** : V1 réalisée (plan rédigé après coup, le 2026-12-11) ; V2 validée le 2026-12-18

Les sections 1 à 6 décrivent la V1, écrite après l'implémentation : les étapes sont celles qui
ont été suivies, une par commit sur `main`. La section 7 est le plan de la V2, écrit avant le code
et suivi sur la branche `feature/liste-v2`.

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

État de la V1. Depuis la V2, chaque critère a un test automatique : voir la section 7.3
(les noms de tests proposés ci-dessous ont changé).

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

## 7. Plan de la V2 (US-04 et tests de la V1)

### 7.1. Décisions techniques

- Échappement dans `ItemRepository.list` : `\`, `%` et `_` préfixés par `\`, puis
  `ilike(..., escape="\\")`. Le service et la route ne changent pas.
- `q` limité à 100 caractères dans la route (`Query(max_length=100)`) : 422 au-delà.
- Frontend : `page` et `disponible` lus comme du texte et convertis à la main. Un `page` non
  numérique vaut 1 ; `disponible` ne filtre que s'il vaut `true` (la valeur envoyée par la case).
  FastAPI renvoyait sinon un 422 en JSON avant même d'entrer dans la route.
- Frontend : un 422 de l'API sur la liste (recherche trop longue) affiche `erreur.html` avec
  « La recherche ne doit pas dépasser 100 caractères. », statut 422.
- Tests frontend avec le faux `api_client` de `frontend/tests/conftest.py`, complété d'un
  `list_items` qui filtre et pagine une liste en mémoire comme l'API.

### 7.2. Étapes

#### Étape 1 — Tests backend de la liste

- **Objectif** : couvrir ce que l'API fait déjà (recherche, filtre, pagination), sans changer
  le code.
- **Fichiers touchés** : `backend/tests/test_liste.py` (nouveau)
- **Tests** : `test_ac_01_1_recherche_ignore_la_casse`, `test_ac_02_1_filtre_disponible`,
  `test_ac_02_2_sans_filtre_tous_les_objets`, `test_ac_02_3_recherche_et_filtre_combines`,
  `test_liste_skip_et_limit`.
- **Vérification** : `docker compose run --rm backend pytest tests/test_liste.py`

#### Étape 2 — Recherche littérale et longueur limitée (API)

- **Objectif** : `%` et `_` cherchés tels quels, recherche de plus de 100 caractères refusée.
- **Fichiers touchés** : `backend/app/repositories/item.py`, `backend/app/routers/items.py`,
  `backend/tests/test_liste.py`
- **Tests** : `test_ac_04_1_souligne_cherche_tel_quel`, `test_ac_04_2_pourcent_cherche_tel_quel`,
  `test_antislash_cherche_tel_quel`, `test_ac_04_3_recherche_trop_longue_refusee`.
- **Vérification** : « casser la règle » en retirant l'échappement, les tests 04.1 et 04.2
  doivent passer au rouge.

#### Étape 3 — Tests frontend de la V1

- **Objectif** : un test automatique par critère d'US-01 à US-03 (affichage, liens, messages).
- **Fichiers touchés** : `frontend/tests/conftest.py`, `frontend/tests/test_liste.py` (nouveau)
- **Critères couverts** : AC-01.1 à AC-03.6.
- **Vérification** : `docker compose run --rm --no-deps frontend pytest`

#### Étape 4 — Adresses mal formées (frontend)

- **Objectif** : page 1 pour un numéro invalide, pas de filtre pour une valeur inattendue, page
  d'erreur du site pour une recherche trop longue.
- **Fichiers touchés** : `frontend/app/routers/items.py`, `frontend/tests/conftest.py`,
  `frontend/tests/test_liste.py`
- **Critères couverts** : AC-04.3, AC-04.4, AC-04.5.

#### Étape 5 — Numéro de page très grand (ajoutée pendant la recette)

- **Constat** : `/items?page=99999999999999999999999` renvoyait une erreur 500. Le `skip`
  calculé dépasse la capacité d'un BIGINT et PostgreSQL refuse la requête (`bigint out of
  range`). Le défaut existait déjà dans l'API (`/items?skip=...` directement), la V2 l'a
  seulement rendu visible en acceptant n'importe quel nombre dans `page`.
- **Fichiers touchés** : `backend/app/routers/items.py` (`skip` borné à `SKIP_MAX = 1 000 000`),
  `frontend/app/routers/items.py` (`page` borné à `PAGE_MAX = 10 000`), les deux `test_liste.py`.
- **Tests** : backend `test_skip_trop_grand_refuse`, frontend
  `test_page_tres_grande_affichee_vide` (« Cette page est vide », comme AC-03.5).

#### Corrections après la revue

- Le message « recherche trop longue » n'est affiché que si l'API refuse bien `q` ; un autre
  refus passe par la page d'erreur générale (`_vise_la_recherche`).
- Limite de 100 caractères dans une constante `RECHERCHE_MAX`, reprise par le template.
- Pas de lien « Suivant » sur la page `PAGE_MAX` (il ramenait sur la même page).
- Tests : `test_autre_refus_de_l_api_pas_presente_comme_recherche_trop_longue`,
  `test_pas_de_lien_suivant_a_la_derniere_page_possible`.

### 7.3. Traçabilité de la V2

| Critère | Test(s) | Étape |
|---|---|---|
| AC-01.1 | backend `test_ac_01_1_recherche_ignore_la_casse`, frontend `test_ac_01_1_...` | 1, 3 |
| AC-01.2 à AC-01.4 | frontend `test_ac_01_2_...` à `test_ac_01_4_...` | 3 |
| AC-02.1 à AC-02.3 | backend et frontend `test_ac_02_x_...` | 1, 3 |
| AC-02.4 | frontend `test_ac_02_4_...` | 3 |
| AC-03.1 à AC-03.6 | frontend `test_ac_03_x_...` | 3 |
| AC-04.1, AC-04.2 | backend `test_ac_04_1_...`, `test_ac_04_2_...` | 2 |
| AC-04.3 | backend `test_ac_04_3_...`, frontend `test_ac_04_3_...` | 2, 4 |
| AC-04.4, AC-04.5 | frontend `test_ac_04_4_...`, `test_ac_04_5_...` | 4 |

### 7.4. Migration et retour arrière

Pas de migration. Retour arrière : revert du merge de la PR.

### 7.5. Recette

1. `/items?q=_` et `/items?q=%25` : seuls les titres qui contiennent le caractère.
2. `/items?q=` suivi de 101 caractères : page du site « La recherche ne doit pas dépasser
   100 caractères. ».
3. `/items?page=abc` : première page. `/items?disponible=abc` : liste sans filtre.
4. Rejouer les étapes 2, 6 et 8 de la section 6 : rien n'a changé pour la V1.
