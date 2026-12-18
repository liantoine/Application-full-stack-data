"""Liste des objets : recherche par titre, filtre disponible, pagination (feature liste)."""

from collections.abc import Callable
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Item, User

CreerObjets = Callable[..., list[Item]]


@pytest.fixture
def objets(db: Session, alice: User) -> CreerObjets:
    """Crée des objets d'Alice : un titre seul (disponible) ou un couple (titre, disponible)."""

    def creer(*titres: str | tuple[str, bool]) -> list[Item]:
        crees = []
        for titre in titres:
            titre, disponible = titre if isinstance(titre, tuple) else (titre, True)
            item = Item(owner_id=alice.id, titre=titre, tarif_jour=Decimal("5"), disponible=disponible)
            db.add(item)
            crees.append(item)
        db.flush()
        return crees

    return creer


def _titres(client: TestClient, **params: object) -> list[str]:
    response = client.get("/items", params=params)
    assert response.status_code == 200
    return [item["titre"] for item in response.json()]


def test_ac_01_1_recherche_ignore_la_casse(client: TestClient, objets: CreerObjets) -> None:
    objets("Perceuse", "Perceuse recette", "Tente")

    assert _titres(client, q="perc") == ["Perceuse", "Perceuse recette"]
    assert _titres(client, q="PERC") == ["Perceuse", "Perceuse recette"]


def test_ac_02_1_filtre_disponible(client: TestClient, objets: CreerObjets) -> None:
    objets(("Tente", False), "Hamac")

    assert _titres(client, disponible=True) == ["Hamac"]


def test_ac_02_2_sans_filtre_tous_les_objets(client: TestClient, objets: CreerObjets) -> None:
    objets(("Tente", False), "Hamac")

    assert _titres(client) == ["Tente", "Hamac"]


def test_ac_02_3_recherche_et_filtre_combines(client: TestClient, objets: CreerObjets) -> None:
    objets("Perceuse", ("Perceuse en panne", False), "Hamac")

    assert _titres(client, q="perc", disponible=True) == ["Perceuse"]


def test_liste_skip_et_limit(client: TestClient, objets: CreerObjets) -> None:
    objets(*(f"Objet {n:02d}" for n in range(1, 26)))

    assert _titres(client, limit=10) == [f"Objet {n:02d}" for n in range(1, 11)]
    assert _titres(client, skip=20, limit=10) == [f"Objet {n:02d}" for n in range(21, 26)]
    assert _titres(client, skip=30, limit=10) == []


# --- US-04 : recherche littérale et longueur limitée (V2) ---


def test_ac_04_1_souligne_cherche_tel_quel(client: TestClient, objets: CreerObjets) -> None:
    objets("Clé_12", "Clé 12 mm")

    assert _titres(client, q="_") == ["Clé_12"]


def test_ac_04_2_pourcent_cherche_tel_quel(client: TestClient, objets: CreerObjets) -> None:
    objets("Remise 50%", "Perceuse")

    assert _titres(client, q="%") == ["Remise 50%"]


def test_antislash_cherche_tel_quel(client: TestClient, objets: CreerObjets) -> None:
    # \ est le caractère d'échappement choisi : il doit lui-même être échappé
    objets("Câble USB\\C", "Câble USB C")

    assert _titres(client, q="\\") == ["Câble USB\\C"]
    assert _titres(client, q="B\\C") == ["Câble USB\\C"]


def test_ac_04_3_recherche_trop_longue_refusee(client: TestClient, objets: CreerObjets) -> None:
    objets("Perceuse")

    assert client.get("/items", params={"q": "p" * 100}).status_code == 200
    response = client.get("/items", params={"q": "p" * 101})

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", "q"]


def test_skip_trop_grand_refuse(client: TestClient) -> None:
    # Trouvé pendant la recette : un skip au-delà d'un BIGINT donnait une erreur 500
    assert client.get("/items", params={"skip": 1_000_000}).status_code == 200
    assert client.get("/items", params={"skip": 1_000_001}).status_code == 422
    assert client.get("/items", params={"skip": 10**20}).status_code == 422
