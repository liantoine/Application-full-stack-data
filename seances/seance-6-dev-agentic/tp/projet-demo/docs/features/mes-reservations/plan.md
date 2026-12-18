# Plan d'implémentation — Mes réservations

**Fiche** : [fiche.md](fiche.md)
**Statut** : validé

## 1. Rappel du périmètre

- User stories couvertes : US-01 (mes emprunts), US-02 (prêts de mes objets), US-03 (filtre
  par statut), US-04 (agir depuis la page), US-05 (protéger les réservations des autres).
- Hors plan : pagination de la page, formulaire d'avis sur la page, notifications,
  modification des dates, refus « introuvable » pour l'annulation ou la clôture par un tiers
  (voir fiche, sections 5 et 9).

## 2. Décisions retenues

Reprises de la fiche :

- Une seule liste « mes réservations » côté API (emprunteur ou propriétaire de l'objet) ; le
  frontend range chaque ligne dans sa section selon le propriétaire de l'objet.
- Liste d'un objet : même réponse pour tous, mais emprunteur vidé pour les tiers.
- Détail d'une réservation demandé par un tiers : introuvable, même message qu'un numéro qui
  n'existe pas.
- Filtre par statut fait par l'API ; ordre : actives d'abord (de la plus proche à la plus
  lointaine), puis le reste du plus récent au plus ancien.
- Titre de l'objet, propriétaire, emprunteur et « avis laissé » inclus dans la réponse.
- Après une action sur la page, retour sur « Mes réservations », chemin de retour limité aux
  chemins locaux.

Décisions techniques :

- `GET /reservations` sans `item_id` : réservations dont je suis l'emprunteur ou dont je
  possède l'objet (jointure sur `items`). Avec `item_id` : toutes celles de l'objet.
- Masquage : le service ne modifie jamais l'objet SQLAlchemy (il serait enregistré au commit).
  Il renvoie des `ReservationRead` et vide `borrower_id` et `borrower` pour les tiers avec
  `model_copy`. Le service construit donc la réponse, comme `AvisService.reputation`.
- `ReservationService.obtenir` reste tel quel (utilisé par l'annulation et la clôture, qui
  gardent leur 403). Nouvelle méthode `obtenir_pour(id, current_user_id)` pour le détail.
- `ReservationRead` enrichi : `item` (`id`, `titre`, `owner`), `borrower` (`OwnerRead` ou
  `null`), `avis_laisse`. `borrower_id` devient `int | None`. Les champs existants restent
  (la page de l'annonce s'en sert).
- Filtre : paramètre `statut` (`Literal["active", "annulee", "terminee"]`), 422 sinon.
- Chargement groupé avec `selectinload` (objet et propriétaire, emprunteur, avis).
- Contournement trouvé en écrivant le plan : la réputation publique d'un objet
  (`GET /items/{id}/avis`) donne le `reservation_id` et le nom de l'auteur de chaque avis, ce
  qui permet de retrouver qui a emprunté sur quel créneau (AC-05.2). La liste publique passe
  sur un schéma `AvisPublicRead` sans `reservation_id` ; la réponse à la création d'un avis
  (vue par son auteur) le garde. La page de l'annonce utilise désormais `avis_laisse`.
- Frontend : nouvelle page `GET /mes-reservations?statut=...`, lien « Mes réservations » dans
  le menu. Le formulaire d'action envoie un champ `retour` (chemin local) au lieu d'`item_id`.
- Tests frontend : le projet n'en avait pas. Ajout de `frontend/tests/` (pytest + `TestClient`,
  `api_client` remplacé par un faux) pour que les critères d'affichage aient aussi leur test.

## 3. Étapes

### Étape 1 — Restreindre la lecture des réservations (US-05)

- **Objectif** : fermer la fuite avant d'ajouter des informations aux réponses.
- **Fichiers touchés** :
  - `backend/app/models/reservation.py` (propriété `avis_laisse`, ajoutée en cours d'étape)
  - `backend/app/schemas/reservation.py`
  - `backend/app/repositories/reservation.py`
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/app/schemas/avis.py` (réputation sans `reservation_id` ; le router des avis et ses
    tests n'ont finalement pas eu à changer)
  - `backend/tests/conftest.py` (fixture `item_tente` à Carol)
  - `backend/tests/test_visibilite.py` (nouveau)
  - `backend/tests/test_autorisation.py`
  - `frontend/app/routers/items.py`, `frontend/app/templates/items/detail.html` (avis laissé lu
    sur la réservation, plus dans la réputation)
- **Changements** :
  - `ReservationRepository.list_pour(user_id)` et `ReservationRepository.list_par_item(item_id)`
    (remplace `list`).
  - `ReservationService.lister(current_user_id, item_id=None, ...)` -> `list[ReservationRead]`,
    emprunteur vidé pour les tiers ; `obtenir_pour` -> `RessourceIntrouvable` pour un tiers.
  - `ReservationRead.borrower_id: int | None` ; `avis_laisse` ajouté dès cette étape pour que
    la page de l'annonce n'ait plus besoin de `reservation_id` dans la réputation. Vidé aussi
    pour un tiers (relevé à la revue, voir `review.md`).
  - Matrice : `GET /reservations/{resa}` par Carol passe de 200 à 404, ligne Alice ajoutée.
- **Tests à écrire** :
  - `test_ac_05_1_la_liste_sans_objet_ne_montre_que_mes_reservations`
  - `test_ac_05_2_un_tiers_ne_peut_pas_identifier_l_emprunteur`
  - `test_ac_05_2_la_reputation_ne_relie_pas_un_avis_a_une_reservation`
  - `test_ac_05_2_un_tiers_ne_sait_pas_quel_pret_a_recu_un_avis` (ajouté à la revue)
  - `test_ac_05_3_emprunteur_et_preteur_voient_l_emprunteur` (paramétré Alice, Bob)
  - `test_ac_05_4_detail_refuse_a_un_tiers_comme_introuvable`
  - `test_ac_05_5_detail_visible_par_emprunteur_et_preteur` (paramétré Alice, Bob)
  - `test_ac_05_6_detail_d_une_reservation_inexistante`
- **Critères d'acceptation couverts** : AC-05.1 à AC-05.6
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest -k "ac_05 or matrice or avis"
  ```

### Étape 2 — Liste enrichie, filtrée et triée (backend de US-01 à US-03)

- **Objectif** : une seule réponse suffit pour afficher une ligne de « Mes réservations ».
- **Fichiers touchés** :
  - `backend/app/schemas/reservation.py`
  - `backend/app/repositories/reservation.py`
  - `backend/app/services/reservation.py`
  - `backend/app/routers/reservations.py`
  - `backend/tests/test_mes_reservations.py` (nouveau)
- **Changements** :
  - `ItemResumeRead(id, titre, owner)`, `ReservationRead.item`, `ReservationRead.borrower`.
  - Paramètre `statut` sur `GET /reservations`, filtre dans le repository.
  - Tri : `CASE statut = 'active'`, puis `date_debut` croissante pour les actives,
    décroissante pour les autres.
  - `selectinload(item -> owner, borrower, avis)`.
- **Tests à écrire** :
  - `test_ac_01_1_mes_emprunts_avec_objet_proprietaire_dates_statut`
  - `test_ac_01_2_la_reservation_d_un_autre_n_apparait_pas`
  - `test_ac_01_3_aucun_emprunt`
  - `test_ac_02_1_prets_de_mes_objets_avec_emprunteur`
  - `test_ac_02_2_mon_emprunt_chez_un_autre_est_un_emprunt`
  - `test_ac_02_3_un_pret_entre_deux_autres_n_apparait_pas`
  - `test_ac_02_4_aucun_pret`
  - `test_ac_03_1_filtre_en_cours`
  - `test_ac_03_2_sans_filtre_tout_est_renvoye`
  - `test_ac_03_3_filtre_inconnu_refuse`
  - `test_ac_03_4_filtre_sans_resultat`
  - `test_actives_d_abord_puis_historique_du_plus_recent`
  - `test_avis_laisse_indique_sur_la_reservation`
- **Critères d'acceptation couverts** : partie API de AC-01.1 à AC-03.4
- **Vérification** :

  ```bash
  docker compose run --rm backend pytest
  ```

### Étape 3 — Page « Mes réservations » (US-01 à US-03)

- **Objectif** : la page avec ses deux sections et le filtre.
- **Fichiers touchés** :
  - `frontend/app/api_client.py`
  - `frontend/app/routers/reservations.py`
  - `frontend/app/templates/reservations/mes_reservations.html` (nouveau)
  - `frontend/app/templates/base.html` (lien dans le menu)
  - `frontend/requirements.txt`, `frontend/Dockerfile`, `docker-compose.yml` (pytest, dossier tests)
  - `frontend/pytest.ini`, `frontend/tests/__init__.py`, `frontend/tests/conftest.py`,
    `frontend/tests/test_mes_reservations.py` (nouveaux)
  - `AGENTS.md` (commande des tests frontend, commit à part)
- **Changements** :
  - `ApiClient.list_mes_reservations(token, statut)`.
  - Sans cookie : redirection vers `/connexion?suivant=/mes-reservations`.
  - Section « Mes emprunts » = lignes dont l'objet ne m'appartient pas, « Prêts de mes objets »
    = les autres ; message dédié pour une section vide, sans filtre ou avec filtre.
  - Filtre inconnu : l'API renvoie 422, la route l'attrape et affiche « Filtre de statut
    invalide. » (pas dans le gestionnaire global de `main.py`, prévu au départ : le message
    serait trop vague pour les autres pages).
- **Tests à écrire** (frontend, API simulée) :
  - `test_ac_01_1_section_mes_emprunts`
  - `test_ac_01_3_message_aucun_emprunt`
  - `test_ac_01_4_visiteur_renvoye_vers_la_connexion_puis_la_page`
  - `test_ac_02_1_section_prets_de_mes_objets`
  - `test_ac_02_2_mon_emprunt_range_dans_mes_emprunts`
  - `test_ac_02_4_message_aucun_pret`
  - `test_ac_03_1_filtre_transmis_a_l_api`
  - `test_ac_03_3_filtre_invalide_message`
  - `test_ac_03_4_message_aucun_resultat_pour_le_filtre`
  - `test_lien_dans_le_menu_une_fois_connecte`
- **Critères d'acceptation couverts** : affichage de AC-01.1 à AC-03.4 (AC-01.2, AC-02.3 et
  AC-03.2 sont entièrement côté API, étape 2 : la page n'affiche que ce que l'API renvoie)
- **Vérification** :

  ```bash
  docker compose run --rm frontend pytest
  ```

### Étape 4 — Agir depuis la page (US-04)

- **Objectif** : annuler, clôturer, aller laisser un avis sans quitter la page.
- **Fichiers touchés** :
  - `frontend/app/routers/reservations.py`
  - `frontend/app/routers/auth.py` (`chemin_local` réutilisé)
  - `frontend/app/templates/reservations/mes_reservations.html`
  - `frontend/app/templates/items/detail.html` (champ `retour`)
  - `frontend/tests/test_mes_reservations.py`
- **Changements** :
  - `POST /reservations/{id}` lit `retour` (chemin local, `/items` sinon) ; succès ->
    `retour?action=<statut>`, 409 -> `retour?erreur=conflit`. Le paramètre s'appelait
    `statut=conflit` sur l'annonce : renommé, il aurait été lu comme filtre sur la nouvelle page.
  - Boutons : « Annuler » pour une réservation active (emprunteur et prêteur), « Clôturer »
    pour le prêteur seulement ; lien « Laisser un avis » vers l'annonce si prêt terminé sans
    avis, « Avis laissé » sinon.
- **Tests à écrire** :
  - `test_ac_04_1_annuler_revient_sur_mes_reservations`
  - `test_ac_04_2_cloturer_revient_sur_mes_reservations`
  - `test_ac_04_3_pas_de_cloture_pour_l_emprunteur`
  - `test_ac_04_4_lien_avis_ou_avis_laisse`
  - `test_ac_04_5_action_sur_une_reservation_plus_active`
  - `test_ac_04_1_le_filtre_est_garde_apres_l_action`
  - `test_retour_vers_un_autre_site_refuse`
- **Critères d'acceptation couverts** : AC-04.1 à AC-04.5 (le refus lui-même, côté API, est
  déjà testé par `test_ac_01_4` de la feature avis et les tests d'annulation)
- **Vérification** : `docker compose run --rm frontend pytest`, puis recette (section 6).

## 4. Traçabilité critères -> tests

| Critère | Test(s) | Étape |
|---|---|---|
| AC-01.1 | `test_ac_01_1_mes_emprunts_avec_objet_proprietaire_dates_statut`, `test_ac_01_1_section_mes_emprunts` | 2, 3 |
| AC-01.2 | `test_ac_01_2_la_reservation_d_un_autre_n_apparait_pas` | 2 |
| AC-01.3 | `test_ac_01_3_aucun_emprunt`, `test_ac_01_3_message_aucun_emprunt` | 2, 3 |
| AC-01.4 | `test_ac_01_4_visiteur_renvoye_vers_la_connexion_puis_la_page` | 3 |
| AC-02.1 | `test_ac_02_1_prets_de_mes_objets_avec_emprunteur`, `test_ac_02_1_section_prets_de_mes_objets` | 2, 3 |
| AC-02.2 | `test_ac_02_2_mon_emprunt_chez_un_autre_est_un_emprunt`, `test_ac_02_2_mon_emprunt_range_dans_mes_emprunts` | 2, 3 |
| AC-02.3 | `test_ac_02_3_un_pret_entre_deux_autres_n_apparait_pas` | 2 |
| AC-02.4 | `test_ac_02_4_aucun_pret`, `test_ac_02_4_message_aucun_pret` | 2, 3 |
| AC-03.1 | `test_ac_03_1_filtre_en_cours`, `test_ac_03_1_filtre_transmis_a_l_api` | 2, 3 |
| AC-03.2 | `test_ac_03_2_sans_filtre_tout_est_renvoye` | 2 |
| AC-03.3 | `test_ac_03_3_filtre_inconnu_refuse`, `test_ac_03_3_filtre_invalide_message` | 2, 3 |
| AC-03.4 | `test_ac_03_4_filtre_sans_resultat`, `test_ac_03_4_message_aucun_resultat_pour_le_filtre` | 2, 3 |
| AC-04.1 | `test_ac_04_1_annuler_revient_sur_mes_reservations` | 4 |
| AC-04.2 | `test_ac_04_2_cloturer_revient_sur_mes_reservations` | 4 |
| AC-04.3 | `test_ac_04_3_pas_de_cloture_pour_l_emprunteur` | 4 |
| AC-04.4 | `test_ac_04_4_lien_avis_ou_avis_laisse` | 4 |
| AC-04.5 | `test_ac_04_5_action_sur_une_reservation_plus_active` | 4 |
| AC-05.1 | `test_ac_05_1_la_liste_sans_objet_ne_montre_que_mes_reservations` | 1 |
| AC-05.2 | `test_ac_05_2_un_tiers_ne_peut_pas_identifier_l_emprunteur`, `test_ac_05_2_la_reputation_ne_relie_pas_un_avis_a_une_reservation`, `test_ac_05_2_un_tiers_ne_sait_pas_quel_pret_a_recu_un_avis` | 1 |
| AC-05.3 | `test_ac_05_3_emprunteur_et_preteur_voient_l_emprunteur` | 1 |
| AC-05.4 | `test_ac_05_4_detail_refuse_a_un_tiers_comme_introuvable` | 1 |
| AC-05.5 | `test_ac_05_5_detail_visible_par_emprunteur_et_preteur` | 1 |
| AC-05.6 | `test_ac_05_6_detail_d_une_reservation_inexistante` | 1 |

## 5. Migration et retour arrière

- Aucune migration : seules les réponses de l'API et le frontend changent.
- Retour arrière : revert des commits de la branche. Attention, revenir en arrière rouvre la
  fuite de l'étape 1.

## 6. Recette manuelle

1. `docker compose up --build`, trois comptes : Alice (vélo), Carol (tente), Bob.
2. Bob réserve le vélo, Alice réserve la tente, Carol réserve le vélo sur un autre créneau.
3. Bob, menu « Mes réservations » : le vélo dans « Mes emprunts » avec Alice comme
   propriétaire ; « Prêts de mes objets » vide avec son message ; rien sur la réservation de Carol.
4. Alice : la tente dans « Mes emprunts », les réservations de Bob et Carol sur le vélo dans
   « Prêts de mes objets », avec le nom de l'emprunteur.
5. Carol, page du vélo : la réservation de Bob apparaît sans bouton ; `GET /reservations/{id}`
   de Bob dans l'API (Swagger, jeton de Carol) -> 404.
6. Alice clôture la réservation de Bob depuis la page : message de confirmation, statut
   « terminée ». Bob voit « Laisser un avis », le suit, laisse l'avis, revient : « Avis laissé ».
7. Filtres « en cours », « terminées » ; `?statut=xyz` à la main -> message d'erreur.
8. Deux onglets : annuler dans l'un, clôturer dans l'autre -> « n'est plus active ».
9. Déconnecté, `/mes-reservations` -> connexion, puis retour sur la page.
