# Plan d'implémentation — Modifier et supprimer son annonce

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé
**Branche** : `feature/gerer-annonce`

## 1. Rappel du périmètre

- User stories couvertes : US-01 (modifier son annonce), US-02 (supprimer son annonce).
- Hors plan : archivage, page « Mes annonces », notifications (fiche, sections 5 et 8).

## 2. Décisions retenues

Reprises de la fiche : suppression refusée s'il existe une réservation active ; sinon
suppression avec l'historique (cascade existante) ; page de confirmation ; formulaire de
création réutilisé ; tous les champs envoyés à la modification.

Décisions techniques :

- Backend : `ItemRepository.a_une_reservation_active(item_id)` (`SELECT EXISTS`), appelé par
  `ItemService.supprimer` après le contrôle du propriétaire. Il lève `ConflitMetier` (409) :
  un tiers reçoit donc 403 sans apprendre si l'objet a des réservations.
- Pas de migration, pas de nouvelle route API.
- Frontend : `ApiClient.update_item(token, item_id, data)` et `delete_item(token, item_id)`.
- Routes frontend : `GET` et `POST /items/{id}/modifier`, `GET` et `POST /items/{id}/supprimer`.
  Les pages `GET` appellent `/auth/me` : sans jeton, le 401 renvoie vers la connexion
  (gestionnaire existant) ; un non-propriétaire reçoit la page d'erreur 403. Le backend
  revérifie à l'envoi.
- `form.html` reçoit `action`, `titre_page` et `bouton` (valeurs par défaut = création).
- Case « Disponible » : `Form(False)` comme à la création, donc décochée = `false` envoyé.
- Description vide envoyée comme `null` (efface la description).
- Messages : `?modification=ok` sur l'annonce, `?suppression=ok` sur la liste. Refus 409 :
  page de confirmation réaffichée avec le message de l'API, statut 409.

## 3. Étapes

### Étape 1 — Règle de suppression (backend)

- **Fichiers touchés** : `backend/app/repositories/item.py`, `backend/app/services/item.py`,
  `backend/tests/test_gerer_annonce.py` (nouveau), `backend/tests/test_autorisation.py`
- **Tests** : `test_ac_02_3_suppression_refusee_si_reservation_active`,
  `test_ac_02_4_suppression_avec_historique`, `test_ac_02_5_un_tiers_ne_peut_pas_supprimer`,
  `test_ac_02_6_seconde_suppression_introuvable`, `test_ac_01_3_modification_enregistree`,
  `test_ac_01_4_description_videe`, `test_ac_01_5_modification_invalide_refusee`.
- Matrice d'autorisation : la suppression par Alice vise un objet qui a une réservation
  active (`reservation_bob`) : 204 devient 409, comme les lignes des avis où l'utilisateur
  passe l'autorisation puis bute sur une règle. Le 204 est couvert par `test_ac_02_4`.
- **Vérification** : « casser la règle » en retirant le contrôle, `test_ac_02_3` doit passer au
  rouge.

### Étape 2 — Modifier son annonce (frontend)

- **Fichiers touchés** : `frontend/app/api_client.py`, `frontend/app/routers/items.py`,
  `frontend/app/templates/items/form.html`, `frontend/app/templates/items/detail.html`,
  `frontend/tests/conftest.py`, `frontend/tests/test_gerer_annonce.py` (nouveau)
- **Critères couverts** : AC-01.1 à AC-01.8.
- **Écart** : `frontend/tests/test_avis.py` touché aussi. Le faux `get_item` renvoyait un objet
  pour n'importe quel numéro ; il renvoie maintenant 404 si l'objet n'est pas dans sa liste, le
  test du formulaire d'avis déclare donc son objet.

### Étape 3 — Supprimer son annonce (frontend)

- **Fichiers touchés** : `frontend/app/api_client.py`, `frontend/app/routers/items.py`,
  `frontend/app/templates/items/supprimer.html` (nouveau), `frontend/app/templates/items/list.html`,
  `frontend/tests/conftest.py`, `frontend/tests/test_gerer_annonce.py`
- **Critères couverts** : AC-02.1 à AC-02.6.

### Corrections après la revue

- Un 422 de l'API à la modification réaffichait le formulaire même pour un tiers ou une annonce
  inexistante : l'API valide le corps avant que le service ne vérifie l'annonce. Le frontend
  revérifie l'annonce avant de réafficher (403 ou 404 sinon). Le faux `update_item` des tests
  suivait l'ordre inverse de l'API, ce qui cachait le défaut : corrigé.
- Tests ajoutés : `test_ac_01_6_un_tiers_avec_une_saisie_invalide`, cas POST dans
  `test_ac_01_8_annonce_inexistante`, `test_formulaire_de_creation_inchange`.
- Écart de découpage : `delete_item` (client API et faux client) est arrivé avec l'étape 2.

## 4. Traçabilité critères -> tests

| Critère | Test(s) | Étape |
|---|---|---|
| AC-01.1 | frontend `test_ac_01_1_...` | 2 |
| AC-01.2 | frontend `test_ac_01_2_...` | 2 |
| AC-01.3 | backend et frontend `test_ac_01_3_...` | 1, 2 |
| AC-01.4 | backend et frontend `test_ac_01_4_...` | 1, 2 |
| AC-01.5 | backend et frontend `test_ac_01_5_...` | 1, 2 |
| AC-01.6 | frontend `test_ac_01_6_...` (+ matrice d'autorisation, PATCH 403) | 2 |
| AC-01.7 | frontend `test_ac_01_7_...` | 2 |
| AC-01.8 | frontend `test_ac_01_8_...` | 2 |
| AC-02.1 | frontend `test_ac_02_1_...` | 3 |
| AC-02.2 | frontend `test_ac_02_2_...` | 3 |
| AC-02.3 | backend et frontend `test_ac_02_3_...` | 1, 3 |
| AC-02.4 | backend `test_ac_02_4_...` | 1 |
| AC-02.5 | backend et frontend `test_ac_02_5_...` | 1, 3 |
| AC-02.6 | backend et frontend `test_ac_02_6_...` | 1, 3 |

## 5. Migration et retour arrière

Pas de migration. Retour arrière : revert du merge de la PR (la suppression redevient possible
avec des réservations actives).

## 6. Recette

1. Se connecter en propriétaire, ouvrir une annonce : liens « Modifier » et « Supprimer ».
2. Modifier le tarif et décocher « Disponible » : message, tarif et statut changés.
3. Titre de 2 caractères : formulaire réaffiché avec l'erreur et la saisie.
4. Se connecter avec un autre compte : pas de liens ; `/items/<id>/modifier` donne « pas le
   droit ».
5. Réserver l'objet avec l'autre compte, puis tenter la suppression en propriétaire : refusée.
6. Annuler la réservation, supprimer : retour à la liste avec le message, l'annonce a disparu.
