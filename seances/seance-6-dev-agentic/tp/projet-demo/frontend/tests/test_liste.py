"""Page liste des objets : recherche, filtre, pagination (feature liste, US-01 à US-04)."""

import html
import re

from fastapi.testclient import TestClient

from tests.conftest import FausseApi, objet


def _titres(page: str) -> list[str]:
    return [html.unescape(t) for t in re.findall(r'<a href="/items/\d+">(.*?)</a>', page)]


def _lien(page: str, texte: str) -> str | None:
    trouve = re.search(rf'<a href="([^"]*)">{texte}</a>', page)
    return html.unescape(trouve.group(1)) if trouve else None


def _objets(nombre: int) -> list[dict]:
    return [objet(n, f"Objet {n:02d}") for n in range(1, nombre + 1)]


# --- US-01 : rechercher par titre ---


def test_ac_01_1_recherche_par_titre(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = [objet(1, "Perceuse"), objet(2, "Perceuse recette"), objet(3, "Tente")]

    for recherche in ("perc", "PERC"):
        response = visiteur.get("/items", params={"q": recherche})

        assert response.status_code == 200
        assert _titres(response.text) == ["Perceuse", "Perceuse recette"]


def test_ac_01_2_recherche_vide_liste_complete(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = [objet(1, "Perceuse"), objet(2, "Tente")]

    response = visiteur.get("/items", params={"q": "   "})

    assert _titres(response.text) == ["Perceuse", "Tente"]
    assert api.appels[-1] == ("list_items", 0, 11, None, None)


def test_ac_01_3_aucun_resultat(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = [objet(1, "Perceuse")]

    response = visiteur.get("/items", params={"q": "zzzz"})

    assert "Aucun objet ne correspond à votre recherche." in response.text
    assert _lien(response.text, "Voir tous les objets") == "/items"


def test_ac_01_4_recherche_reaffichee_sans_etre_interpretee(api: FausseApi, visiteur: TestClient) -> None:
    response = visiteur.get("/items", params={"q": "<script>x"})

    assert 'value="&lt;script&gt;x"' in response.text
    assert "<script>x" not in response.text


# --- US-02 : disponibles seulement ---


def test_ac_02_1_disponibles_seulement(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = [objet(1, "Tente", disponible=False), objet(2, "Hamac")]

    response = visiteur.get("/items", params={"disponible": "true"})

    assert _titres(response.text) == ["Hamac"]
    assert re.search(r'name="disponible" value="true"\s+checked', response.text)


def test_ac_02_2_case_non_cochee_tous_les_objets(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = [objet(1, "Tente", disponible=False), objet(2, "Hamac")]

    response = visiteur.get("/items")

    assert _titres(response.text) == ["Tente", "Hamac"]
    assert api.appels[-1][4] is None  # pas de disponible=false envoyé à l'API


def test_ac_02_3_recherche_et_filtre(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = [objet(1, "Perceuse"), objet(2, "Perceuse en panne", disponible=False), objet(3, "Hamac")]

    response = visiteur.get("/items", params={"q": "perc", "disponible": "true"})

    assert _titres(response.text) == ["Perceuse"]


def test_ac_02_4_aucun_disponible_ne_correspond(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = [objet(1, "Tente", disponible=False)]

    response = visiteur.get("/items", params={"q": "tente", "disponible": "true"})

    assert "Aucun objet ne correspond à votre recherche." in response.text


# --- US-03 : pagination ---


def test_ac_03_1_premiere_page(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = _objets(25)

    response = visiteur.get("/items")

    assert _titres(response.text) == [f"Objet {n:02d}" for n in range(1, 11)]
    assert _lien(response.text, "Suivant") == "/items?page=2"
    assert _lien(response.text, "Précédent") is None


def test_ac_03_2_derniere_page(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = _objets(25)

    response = visiteur.get("/items", params={"page": 3})

    assert _titres(response.text) == [f"Objet {n:02d}" for n in range(21, 26)]
    assert _lien(response.text, "Précédent") == "/items?page=2"
    assert _lien(response.text, "Suivant") is None


def test_ac_03_3_exactement_dix_objets(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = _objets(10)

    response = visiteur.get("/items")

    assert len(_titres(response.text)) == 10
    assert _lien(response.text, "Suivant") is None


def test_ac_03_4_liens_gardent_recherche_et_filtre(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = [objet(n, f"Perceuse {n:02d}") for n in range(1, 26)]

    response = visiteur.get("/items", params={"q": "perc", "disponible": "true", "page": 2})

    assert _lien(response.text, "Précédent") == "/items?q=perc&disponible=true"
    assert _lien(response.text, "Suivant") == "/items?q=perc&disponible=true&page=3"


def test_ac_03_5_page_au_dela_de_la_derniere(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = _objets(5)

    response = visiteur.get("/items", params={"page": 50})

    assert "Cette page est vide." in response.text
    assert _lien(response.text, "Revenir à la première page") == "/items"


def test_ac_03_6_page_zero_ou_negative(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = _objets(25)

    for numero in (0, -3):
        response = visiteur.get("/items", params={"page": numero})

        assert _titres(response.text)[0] == "Objet 01"


# --- US-04 : adresses mal formées (V2) ---


def test_ac_04_3_recherche_trop_longue_refusee(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = [objet(1, "Perceuse")]

    response = visiteur.get("/items", params={"q": "p" * 101})

    assert response.status_code == 422
    assert "La recherche ne doit pas dépasser 100 caractères." in response.text
    assert _titres(response.text) == []


def test_ac_04_4_page_pas_un_nombre(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = _objets(25)

    for numero in ("abc", "2.5", "--3", ""):
        response = visiteur.get("/items", params={"page": numero})

        assert response.status_code == 200
        assert _titres(response.text)[0] == "Objet 01"


def test_ac_04_5_filtre_valeur_inattendue(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = [objet(1, "Tente", disponible=False), objet(2, "Hamac")]

    response = visiteur.get("/items", params={"disponible": "abc"})

    assert response.status_code == 200
    assert _titres(response.text) == ["Tente", "Hamac"]
    assert not re.search(r'name="disponible" value="true"\s+checked', response.text)


def test_page_tres_grande_affichee_vide(api: FausseApi, visiteur: TestClient) -> None:
    api.objets = _objets(5)

    response = visiteur.get("/items", params={"page": "99999999999999999999999"})

    assert response.status_code == 200
    assert "Cette page est vide." in response.text
    assert api.appels[-1][1] <= 1_000_000  # skip envoyé à l'API, sous sa borne


def test_autre_refus_de_l_api_pas_presente_comme_recherche_trop_longue(
    api: FausseApi, visiteur: TestClient, monkeypatch
) -> None:
    # Revue : seul un refus de q doit donner le message sur la recherche
    from app.routers import items

    monkeypatch.setattr(items, "PAGE_MAX", 10**9)

    response = visiteur.get("/items", params={"page": 200_000})

    assert response.status_code == 422
    assert "La recherche ne doit pas dépasser" not in response.text
    assert "Une erreur est survenue." in response.text


def test_pas_de_lien_suivant_a_la_derniere_page_possible(
    api: FausseApi, visiteur: TestClient, monkeypatch
) -> None:
    from app.routers import items

    monkeypatch.setattr(items, "PAGE_MAX", 2)
    api.objets = _objets(25)

    response = visiteur.get("/items", params={"page": 2})

    assert _lien(response.text, "Suivant") is None
