"""Formulaire d'avis de la page annonce (feature avis)."""

from fastapi.testclient import TestClient

from tests.conftest import FausseApi, objet


def _envoyer(navigateur: TestClient, note: str):
    return navigateur.post(
        "/reservations/1/avis", data={"item_id": "10", "note": note, "commentaire": ""}
    )


def test_note_entiere_envoyee_comme_entier(api: FausseApi, navigateur_bob: TestClient) -> None:
    response = _envoyer(navigateur_bob, " 4 ")

    assert response.status_code == 303
    assert api.appels[-1] == ("create_avis", 1, 4, None)


def test_note_pas_un_entier_reaffiche_le_formulaire(api: FausseApi, navigateur_bob: TestClient) -> None:
    api.objets = [objet(10, "Vélo de ville")]  # le formulaire réaffiché a besoin de l'annonce
    # Relecture de la PR #1 : "²" passait isdigit() puis faisait planter int() (erreur 500)
    for note in ("²", "3.5", "abc", "--3"):
        response = _envoyer(navigateur_bob, note)

        assert response.status_code == 422
        assert api.appels[-1] == ("create_avis", 1, note, None)
