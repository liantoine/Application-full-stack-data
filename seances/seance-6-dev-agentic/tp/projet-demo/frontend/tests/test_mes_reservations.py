"""Page « Mes réservations » (US-01 à US-04, affichage et redirections)."""

from fastapi.testclient import TestClient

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
    for attendu in ("Vélo de ville", "Alice", "Tente 2 places", "Carol", "2026-09-01", "2026-09-05",
                    "en cours", "terminée"):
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
        "/connexion", data={"email": "bob@esiee.fr", "password": "x" * 12, "suivant": "/mes-reservations"}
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


def test_ac_02_2_mon_emprunt_range_dans_mes_emprunts(api: FausseApi, navigateur_alice: TestClient) -> None:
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


def test_ac_03_4_message_aucun_resultat_pour_le_filtre(api: FausseApi, navigateur_bob: TestClient) -> None:
    api.reservations = [resa(1, "Vélo de ville", ALICE, BOB)]

    response = navigateur_bob.get("/mes-reservations", params={"statut": "terminee"})

    assert "Aucune réservation « terminée »." in response.text


def test_lien_dans_le_menu_une_fois_connecte(
    api: FausseApi, navigateur_bob: TestClient, visiteur: TestClient
) -> None:
    assert 'href="/mes-reservations"' in navigateur_bob.get("/mes-reservations").text
    assert 'href="/mes-reservations"' not in visiteur.get("/connexion").text
