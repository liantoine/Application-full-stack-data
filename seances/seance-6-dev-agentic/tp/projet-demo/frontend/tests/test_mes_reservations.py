"""Page « Mes réservations » (US-01 à US-04, affichage et redirections)."""

from fastapi.testclient import TestClient

from app.api_client import ApiError
from tests.conftest import ALICE, BOB, CAROL, FausseApi, resa, section

# --- US-01 : mes emprunts ---


def test_ac_01_1_section_mes_emprunts(api: FausseApi, navigateur_bob: TestClient) -> None:
    api.reservations = [
        resa(1, "Vélo de ville", ALICE, BOB),
        resa(2, "Tente 2 places", CAROL, BOB, statut="terminee"),
    ]

    response = navigateur_bob.get("/mes-reservations")

    assert response.status_code == 200
    emprunts = section(response.text, "emprunts")
    attendus = ("Vélo de ville", "Alice", "Tente 2 places", "Carol",
                "2026-09-01", "2026-09-05", "en cours", "terminée")
    for attendu in attendus:
        assert attendu in emprunts
    assert "Vélo de ville" not in section(response.text, "prets")


def test_ac_01_3_message_aucun_emprunt(api: FausseApi, navigateur_bob: TestClient) -> None:
    response = navigateur_bob.get("/mes-reservations")

    assert "Vous n'avez aucun emprunt." in section(response.text, "emprunts")


def test_ac_01_4_visiteur_renvoye_vers_la_connexion_puis_la_page(visiteur: TestClient) -> None:
    response = visiteur.get("/mes-reservations")

    assert response.status_code == 303
    assert response.headers["location"] == "/connexion?suivant=%2Fmes-reservations"

    connexion = visiteur.post(
        "/connexion",
        data={"email": "bob@esiee.fr", "password": "x" * 12, "suivant": "/mes-reservations"},
    )

    assert connexion.status_code == 303
    assert connexion.headers["location"] == "/mes-reservations"


# --- US-02 : prêts de mes objets ---


def test_ac_02_1_section_prets_de_mes_objets(api: FausseApi, navigateur_alice: TestClient) -> None:
    api.reservations = [resa(1, "Vélo de ville", ALICE, BOB), resa(2, "Vélo de ville", ALICE, CAROL)]

    response = navigateur_alice.get("/mes-reservations")

    prets = section(response.text, "prets")
    assert "Bob" in prets and "Carol" in prets
    assert prets.count("Vélo de ville") == 2


def test_ac_02_2_mon_emprunt_range_dans_mes_emprunts(
    api: FausseApi, navigateur_alice: TestClient
) -> None:
    api.reservations = [resa(1, "Vélo de ville", ALICE, BOB), resa(2, "Tente 2 places", CAROL, ALICE)]

    response = navigateur_alice.get("/mes-reservations")

    assert "Tente 2 places" in section(response.text, "emprunts")
    assert "Tente 2 places" not in section(response.text, "prets")


def test_ac_02_4_message_aucun_pret(api: FausseApi, navigateur_alice: TestClient) -> None:
    api.reservations = [resa(2, "Tente 2 places", CAROL, ALICE)]

    response = navigateur_alice.get("/mes-reservations")

    assert "Aucun de vos objets n'a été réservé." in section(response.text, "prets")


# --- US-03 : filtre ---


def test_ac_03_1_filtre_transmis_a_l_api(api: FausseApi, navigateur_bob: TestClient) -> None:
    api.reservations = [
        resa(1, "Vélo de ville", ALICE, BOB),
        resa(2, "Tente 2 places", CAROL, BOB, statut="annulee"),
    ]

    response = navigateur_bob.get("/mes-reservations", params={"statut": "active"})

    assert ("list_mes_reservations", "active") in api.appels
    assert "Vélo de ville" in response.text
    assert "Tente 2 places" not in response.text


def test_ac_03_3_filtre_invalide_message(api: FausseApi, navigateur_bob: TestClient) -> None:
    response = navigateur_bob.get("/mes-reservations", params={"statut": "perdue"})

    assert response.status_code == 422
    assert "Filtre de statut invalide." in response.text


def test_ac_03_4_message_aucun_resultat_pour_le_filtre(
    api: FausseApi, navigateur_bob: TestClient
) -> None:
    api.reservations = [resa(1, "Vélo de ville", ALICE, BOB)]

    response = navigateur_bob.get("/mes-reservations", params={"statut": "terminee"})

    assert "Aucune réservation « terminée »." in response.text


def test_lien_dans_le_menu_une_fois_connecte(
    api: FausseApi, navigateur_bob: TestClient, visiteur: TestClient
) -> None:
    assert 'href="/mes-reservations"' in navigateur_bob.get("/mes-reservations").text
    assert 'href="/mes-reservations"' not in visiteur.get("/connexion").text


# --- US-04 : agir depuis la page ---

PAGE = "/mes-reservations"


def test_ac_04_1_annuler_revient_sur_mes_reservations(
    api: FausseApi, navigateur_bob: TestClient
) -> None:
    response = navigateur_bob.post("/reservations/1", data={"statut": "annulee", "retour": PAGE})

    assert ("update_reservation", 1, "annulee") in api.appels
    assert response.status_code == 303
    assert response.headers["location"] == "/mes-reservations?action=annulee"
    assert "Réservation annulée." in navigateur_bob.get(response.headers["location"]).text


def test_ac_04_1_le_filtre_est_garde_apres_l_action(
    api: FausseApi, navigateur_bob: TestClient
) -> None:
    api.reservations = [resa(1, "Vélo de ville", ALICE, BOB)]

    page = navigateur_bob.get("/mes-reservations", params={"statut": "active"})
    response = navigateur_bob.post(
        "/reservations/1", data={"statut": "annulee", "retour": "/mes-reservations?statut=active"}
    )

    assert 'name="retour" value="/mes-reservations?statut=active"' in page.text
    assert response.headers["location"] == "/mes-reservations?statut=active&action=annulee"


def test_ac_04_2_cloturer_revient_sur_mes_reservations(
    api: FausseApi, navigateur_alice: TestClient
) -> None:
    response = navigateur_alice.post("/reservations/1", data={"statut": "terminee", "retour": PAGE})

    assert ("update_reservation", 1, "terminee") in api.appels
    assert response.headers["location"] == "/mes-reservations?action=terminee"
    assert "Prêt clôturé." in navigateur_alice.get(response.headers["location"]).text


def test_ac_04_3_pas_de_cloture_pour_l_emprunteur(
    api: FausseApi, navigateur_bob: TestClient, navigateur_alice: TestClient
) -> None:
    api.reservations = [resa(1, "Vélo de ville", ALICE, BOB)]

    emprunts_de_bob = section(navigateur_bob.get("/mes-reservations").text, "emprunts")
    prets_d_alice = section(navigateur_alice.get("/mes-reservations").text, "prets")

    assert "Annuler" in emprunts_de_bob
    assert "Clôturer" not in emprunts_de_bob
    assert "Annuler" in prets_d_alice and "Clôturer" in prets_d_alice


def test_ac_04_4_lien_avis_ou_avis_laisse(api: FausseApi, navigateur_bob: TestClient) -> None:
    api.reservations = [
        resa(1, "Vélo de ville", ALICE, BOB, statut="terminee"),
        resa(2, "Tente 2 places", CAROL, BOB, statut="terminee", avis_laisse=True),
    ]

    lignes = section(navigateur_bob.get("/mes-reservations").text, "emprunts").split("<tr>")
    velo = next(ligne for ligne in lignes if "Vélo de ville" in ligne)
    tente = next(ligne for ligne in lignes if "Tente 2 places" in ligne)

    assert '<a href="/items/10">Laisser un avis</a>' in velo
    assert "Avis laissé" in tente and "Laisser un avis" not in tente


def test_ac_04_5_action_sur_une_reservation_plus_active(
    api: FausseApi, navigateur_bob: TestClient
) -> None:
    api.erreur_statut = ApiError(409, "Réservation 1 déjà annulee")

    response = navigateur_bob.post("/reservations/1", data={"statut": "annulee", "retour": PAGE})

    assert response.headers["location"] == "/mes-reservations?erreur=conflit"
    page = navigateur_bob.get(response.headers["location"])
    assert page.status_code == 200
    assert "plus active" in page.text
    assert "Réservation annulée." not in page.text


def test_retour_vers_un_autre_site_refuse(api: FausseApi, navigateur_bob: TestClient) -> None:
    for retour in ("https://exemple.com", "//exemple.com", "/\\exemple.com"):
        response = navigateur_bob.post("/reservations/1", data={"statut": "annulee", "retour": retour})

        assert response.headers["location"].startswith("/items?")
