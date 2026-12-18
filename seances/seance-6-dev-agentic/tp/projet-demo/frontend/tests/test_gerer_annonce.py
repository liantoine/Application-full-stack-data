"""Modifier et supprimer son annonce (feature gerer-annonce), affichage et redirections."""

import html
import re

from fastapi.testclient import TestClient

from tests.conftest import FausseApi, objet


def _velo(api: FausseApi) -> dict:
    velo = {**objet(10, "Vélo de ville"), "description": "Freins neufs", "tarif_jour": "8.50"}
    api.objets = [velo]
    return velo


def _formulaire(**champs: str) -> dict[str, str]:
    return {"titre": "Vélo de ville", "description": "Freins neufs", "tarif_jour": "8.50",
            "disponible": "on", **champs}


# --- US-01 : modifier son annonce ---


def test_ac_01_1_liens_pour_le_proprietaire(api: FausseApi, navigateur_alice: TestClient) -> None:
    _velo(api)

    response = navigateur_alice.get("/items/10")

    assert 'href="/items/10/modifier">Modifier</a>' in response.text
    assert 'href="/items/10/supprimer">Supprimer</a>' in response.text


def test_ac_01_2_formulaire_prerempli(api: FausseApi, navigateur_alice: TestClient) -> None:
    _velo(api)

    response = navigateur_alice.get("/items/10/modifier")

    assert response.status_code == 200
    assert 'action="/items/10/modifier"' in response.text
    assert 'value="Vélo de ville"' in response.text
    assert ">Freins neufs</textarea>" in response.text
    assert 'value="8.50"' in response.text
    assert re.search(r'name="disponible"\s+checked', response.text)


def test_ac_01_3_modification_enregistree(api: FausseApi, navigateur_alice: TestClient) -> None:
    velo = _velo(api)
    formulaire = _formulaire(tarif_jour="9.50")
    del formulaire["disponible"]  # case décochée : le navigateur n'envoie rien

    response = navigateur_alice.post("/items/10/modifier", data=formulaire)

    assert response.status_code == 303
    assert response.headers["location"] == "/items/10?modification=ok"
    assert api.appels[-1] == ("update_item", 10, {
        "titre": "Vélo de ville", "description": "Freins neufs", "tarif_jour": "9.50", "disponible": False,
    })
    annonce = navigateur_alice.get(response.headers["location"]).text
    assert "Annonce mise à jour." in annonce
    assert "9.50 €" in annonce and "Indisponible" in annonce
    assert velo["disponible"] is False


def test_ac_01_4_description_videe(api: FausseApi, navigateur_alice: TestClient) -> None:
    _velo(api)

    navigateur_alice.post("/items/10/modifier", data=_formulaire(description="   "))

    assert api.appels[-1][2]["description"] is None
    assert "Pas de description." in navigateur_alice.get("/items/10").text


def test_ac_01_5_modification_invalide_reaffichee(api: FausseApi, navigateur_alice: TestClient) -> None:
    _velo(api)

    for champs, message in (({"titre": "Vé"}, "titre : "), ({"tarif_jour": "0"}, "tarif_jour : ")):
        response = navigateur_alice.post("/items/10/modifier", data=_formulaire(**champs))

        assert response.status_code == 422
        assert message in response.text
        valeur = next(iter(champs.values()))
        assert f'value="{valeur}"' in response.text  # la saisie est gardée
    assert api.objets[0]["titre"] == "Vélo de ville"


def test_ac_01_6_un_tiers_ne_peut_pas_modifier(api: FausseApi, navigateur_bob: TestClient) -> None:
    _velo(api)

    annonce = navigateur_bob.get("/items/10").text
    formulaire = navigateur_bob.get("/items/10/modifier")
    envoi = navigateur_bob.post("/items/10/modifier", data=_formulaire(titre="Pirate"))

    assert "/modifier" not in annonce and "/supprimer" not in annonce
    assert formulaire.status_code == 403
    assert "pas le droit" in formulaire.text
    assert envoi.status_code == 403
    assert api.objets[0]["titre"] == "Vélo de ville"


def test_ac_01_6_un_tiers_avec_une_saisie_invalide(api: FausseApi, navigateur_bob: TestClient) -> None:
    # Revue : l'API répond 422 avant 403, le frontend ne doit pas réafficher le formulaire
    _velo(api)

    response = navigateur_bob.post("/items/10/modifier", data=_formulaire(titre="Pi"))

    assert response.status_code == 403
    assert "Modifier l'annonce" not in html.unescape(response.text)


def test_ac_01_7_visiteur_renvoye_vers_la_connexion(api: FausseApi, visiteur: TestClient) -> None:
    _velo(api)

    response = visiteur.get("/items/10/modifier")

    assert response.status_code == 303
    assert response.headers["location"] == "/connexion?suivant=%2Fitems%2F10%2Fmodifier"


def test_ac_01_8_annonce_inexistante(api: FausseApi, navigateur_alice: TestClient) -> None:
    for response in (
        navigateur_alice.get("/items/99/modifier"),
        navigateur_alice.post("/items/99/modifier", data=_formulaire(titre="Pi")),
    ):
        assert response.status_code == 404
        assert "Cette page n'existe pas ou plus." in html.unescape(response.text)


def test_formulaire_de_creation_inchange(api: FausseApi, navigateur_alice: TestClient) -> None:
    # Revue : form.html est partagé, la création garde ses textes et son adresse
    response = navigateur_alice.get("/items/new")

    assert "<h1>Proposer un objet</h1>" in response.text
    assert 'action="/items"' in response.text
    assert ">Créer</button>" in response.text
    assert 'href="/items">Retour à la liste</a>' in response.text


# --- US-02 : supprimer son annonce ---


def test_ac_02_1_page_de_confirmation(api: FausseApi, navigateur_alice: TestClient) -> None:
    _velo(api)

    response = navigateur_alice.get("/items/10/supprimer")

    assert response.status_code == 200
    assert "Supprimer « Vélo de ville » ?" in response.text
    assert 'method="post" action="/items/10/supprimer"' in response.text
    assert 'href="/items/10">Annuler, revenir à l' in response.text
    assert api.objets  # afficher la page ne supprime rien


def test_ac_02_2_suppression_confirmee(api: FausseApi, navigateur_alice: TestClient) -> None:
    _velo(api)

    response = navigateur_alice.post("/items/10/supprimer")

    assert response.status_code == 303
    assert response.headers["location"] == "/items?suppression=ok"
    liste = navigateur_alice.get(response.headers["location"]).text
    assert "Annonce supprimée." in liste and "Vélo de ville" not in liste
    assert navigateur_alice.get("/items/10").status_code == 404


def test_ac_02_3_reservation_active_refusee(api: FausseApi, navigateur_alice: TestClient) -> None:
    _velo(api)
    api.objets_reserves = {10}

    response = navigateur_alice.post("/items/10/supprimer")

    assert response.status_code == 409
    assert "réservations actives : annulez-les ou clôturez-les" in response.text
    assert "Supprimer « Vélo de ville » ?" in response.text
    assert api.objets


def test_ac_02_5_un_tiers_ne_peut_pas_supprimer(api: FausseApi, navigateur_bob: TestClient) -> None:
    _velo(api)

    page = navigateur_bob.get("/items/10/supprimer")
    envoi = navigateur_bob.post("/items/10/supprimer")

    assert page.status_code == 403 and envoi.status_code == 403
    assert "pas le droit" in envoi.text
    assert api.objets


def test_ac_02_6_seconde_suppression(api: FausseApi, navigateur_alice: TestClient) -> None:
    _velo(api)
    navigateur_alice.post("/items/10/supprimer")

    response = navigateur_alice.post("/items/10/supprimer")

    assert response.status_code == 404
    assert "Cette page n'existe pas ou plus." in html.unescape(response.text)
