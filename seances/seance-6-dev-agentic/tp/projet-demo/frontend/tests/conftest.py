"""Le frontend est testé sans backend : les méthodes de api_client sont remplacées par un faux.

Ces tests vérifient l'affichage et les redirections. Les règles (qui voit quoi, qui peut
annuler) sont testées côté backend.
"""

import os
import re
from collections.abc import Iterator
from typing import Any

os.environ.setdefault("API_BASE_URL", "http://backend.invalid")  # lu à l'import de api_client

import pytest
from fastapi.testclient import TestClient

from app.api_client import ApiError, api_client
from app.main import app

ALICE = {"id": 1, "email": "alice@esiee.fr", "display_name": "Alice"}
BOB = {"id": 2, "email": "bob@esiee.fr", "display_name": "Bob"}
CAROL = {"id": 3, "email": "carol@esiee.fr", "display_name": "Carol"}
UTILISATEURS = {f"jeton-{u['id']}": u for u in (ALICE, BOB, CAROL)}
STATUTS = ("active", "annulee", "terminee")


def _public(utilisateur: dict) -> dict:
    return {"id": utilisateur["id"], "display_name": utilisateur["display_name"]}


def resa(
    id: int, titre: str, proprietaire: dict, emprunteur: dict,
    statut: str = "active", avis_laisse: bool = False,
) -> dict[str, Any]:
    """Une réservation telle que GET /reservations la renvoie."""
    return {
        "id": id,
        "item_id": id * 10,
        "item": {"id": id * 10, "titre": titre, "owner": _public(proprietaire)},
        "borrower_id": emprunteur["id"],
        "borrower": _public(emprunteur),
        "date_debut": "2026-09-01",
        "date_fin": "2026-09-05",
        "statut": statut,
        "avis_laisse": avis_laisse,
    }


def objet(id: int, titre: str, disponible: bool = True) -> dict[str, Any]:
    """Un objet d'Alice tel que GET /items le renvoie."""
    return {
        "id": id, "owner_id": ALICE["id"], "titre": titre, "description": None,
        "tarif_jour": "5.00", "disponible": disponible, "owner": _public(ALICE),
    }


class FausseApi:
    def __init__(self) -> None:
        self.objets: list[dict[str, Any]] = []
        self.reservations: list[dict[str, Any]] = []
        self.appels: list[tuple] = []
        self.erreur_statut: ApiError | None = None  # levée par update_reservation si définie
        self.objets_reserves: set[int] = set()  # objets avec une réservation active

    def _moi(self, token: str | None) -> dict[str, Any]:
        if token not in UTILISATEURS:
            raise ApiError(401, "Identifiants invalides")
        return UTILISATEURS[token]

    def me(self, token: str | None) -> dict[str, Any]:
        return self._moi(token)

    def login(self, email: str, password: str) -> dict[str, Any]:
        return {"access_token": "jeton-2", "token_type": "bearer", "expires_in": 3600}

    def list_items(
        self, skip: int = 0, limit: int = 20, q: str | None = None, disponible: bool | None = None
    ) -> list[dict]:
        # Même comportement que l'API : titre qui contient q (sans la casse), filtre, skip/limit
        self.appels.append(("list_items", skip, limit, q, disponible))
        if skip > 1_000_000:
            raise ApiError(422, [{"loc": ["query", "skip"], "msg": "Input should be less than or equal to 1000000"}])
        if q is not None and len(q) > 100:
            raise ApiError(422, [{"loc": ["query", "q"], "msg": "String should have at most 100 characters"}])
        trouves = [
            o for o in self.objets
            if (q is None or q.lower() in o["titre"].lower())
            and (disponible is None or o["disponible"] == disponible)
        ]
        return trouves[skip:skip + limit]

    def list_mes_reservations(self, token: str | None, statut: str | None = None) -> list[dict]:
        self._moi(token)
        self.appels.append(("list_mes_reservations", statut))
        if statut is not None and statut not in STATUTS:
            raise ApiError(422, [{"loc": ["query", "statut"], "msg": "Input should be 'active', ..."}])
        return [r for r in self.reservations if statut is None or r["statut"] == statut]

    def _objet(self, item_id: int) -> dict[str, Any]:
        for o in self.objets:
            if o["id"] == item_id:
                return o
        raise ApiError(404, f"Item {item_id} introuvable")

    def _objet_a_moi(self, token: str | None, item_id: int) -> dict[str, Any]:
        moi = self._moi(token)
        o = self._objet(item_id)
        if o["owner_id"] != moi["id"]:
            raise ApiError(403, "Vous n'êtes pas le propriétaire de ce matériel")
        return o

    def get_item(self, item_id: int) -> dict:
        return self._objet(item_id)

    def update_item(self, token: str | None, item_id: int, data: dict[str, Any]) -> dict:
        # Même ordre que l'API : 401, puis 422 (corps validé avant le service), puis 404 / 403
        self._moi(token)
        self.appels.append(("update_item", item_id, data))
        erreurs = []
        if len(data["titre"]) < 3:
            erreurs.append({"loc": ["body", "titre"], "msg": "String should have at least 3 characters"})
        try:
            tarif_valide = float(data["tarif_jour"]) > 0
        except ValueError:
            tarif_valide = False
        if not tarif_valide:
            erreurs.append({"loc": ["body", "tarif_jour"], "msg": "Input should be greater than 0"})
        if erreurs:
            raise ApiError(422, erreurs)
        o = self._objet_a_moi(token, item_id)
        o.update(data)
        return o

    def delete_item(self, token: str | None, item_id: int) -> None:
        self._objet_a_moi(token, item_id)
        self.appels.append(("delete_item", item_id))
        if item_id in self.objets_reserves:
            raise ApiError(
                409, "Cette annonce a des réservations actives : annulez-les ou clôturez-les avant de la supprimer"
            )
        self.objets = [o for o in self.objets if o["id"] != item_id]

    def get_reputation(self, item_id: int) -> dict:
        return {"nombre_avis": 0, "note_moyenne": None, "avis": []}

    def list_reservations(self, token: str | None, item_id: int) -> list[dict]:
        return [r for r in self.reservations if r["item_id"] == item_id]

    def create_avis(
        self, token: str | None, reservation_id: int, note: object, commentaire: str | None
    ) -> dict:
        self._moi(token)
        self.appels.append(("create_avis", reservation_id, note, commentaire))
        if not isinstance(note, int) or not 1 <= note <= 5:
            raise ApiError(422, [{"loc": ["body", "note"], "msg": "Input should be a valid integer"}])
        return {}

    def update_reservation(self, token: str | None, reservation_id: int, statut: str) -> dict:
        self._moi(token)
        self.appels.append(("update_reservation", reservation_id, statut))
        if self.erreur_statut is not None:
            raise self.erreur_statut
        return {}


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch) -> FausseApi:
    fausse = FausseApi()
    noms = (
        "me", "login", "list_items", "list_mes_reservations", "update_reservation",
        "get_item", "get_reputation", "list_reservations", "create_avis", "update_item", "delete_item",
    )
    for nom in noms:
        monkeypatch.setattr(api_client, nom, getattr(fausse, nom))
    return fausse


def _client(utilisateur: dict | None) -> Iterator[TestClient]:
    cookies = {"access_token": f"jeton-{utilisateur['id']}"} if utilisateur else None
    with TestClient(app, follow_redirects=False, cookies=cookies) as client:
        yield client


@pytest.fixture
def visiteur(api: FausseApi) -> Iterator[TestClient]:
    yield from _client(None)


@pytest.fixture
def navigateur_alice(api: FausseApi) -> Iterator[TestClient]:
    yield from _client(ALICE)


@pytest.fixture
def navigateur_bob(api: FausseApi) -> Iterator[TestClient]:
    yield from _client(BOB)


def section(html: str, nom: str) -> str:
    """Contenu d'une <section id="..."> de la page, vide si elle n'existe pas."""
    trouve = re.search(rf'<section id="{nom}">(.*?)</section>', html, re.DOTALL)
    return trouve.group(1) if trouve else ""
