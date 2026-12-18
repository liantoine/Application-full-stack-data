"""US-01 à US-03, côté API : GET /reservations sans item_id = mes réservations.

Alice possède `item_velo`, Carol possède `item_tente`, Bob emprunte.
Le rangement en deux sections est fait par le frontend (frontend/tests).
"""

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Avis, Item, Reservation, User


def _reserver(
    db: Session, item: Item, emprunteur: User, debut: date, statut: str = "active"
) -> Reservation:
    reservation = Reservation(
        item_id=item.id, borrower_id=emprunteur.id,
        date_debut=debut, date_fin=date(debut.year, debut.month, debut.day + 2), statut=statut,
    )
    db.add(reservation)
    db.flush()
    return reservation


@pytest.fixture
def trois_emprunts_de_bob(
    db: Session, item_velo: Item, item_tente: Item, bob: User
) -> dict[str, Reservation]:
    return {
        "active": _reserver(db, item_velo, bob, date(2026, 9, 1)),
        "annulee": _reserver(db, item_velo, bob, date(2026, 10, 1), "annulee"),
        "terminee": _reserver(db, item_tente, bob, date(2026, 8, 1), "terminee"),
    }


def _ids(response) -> set[int]:
    return {r["id"] for r in response.json()}


# --- US-01 : mes emprunts ---


def test_ac_01_1_mes_emprunts_avec_objet_proprietaire_dates_statut(
    client_bob: TestClient, db: Session, reservation_bob: Reservation, item_tente: Item, bob: User
) -> None:
    tente = _reserver(db, item_tente, bob, date(2026, 8, 1), "terminee")

    response = client_bob.get("/reservations")

    assert response.status_code == 200
    par_id = {r["id"]: r for r in response.json()}
    assert par_id.keys() == {reservation_bob.id, tente.id}
    velo = par_id[reservation_bob.id]
    assert velo["item"]["titre"] == "Vélo de ville"
    assert velo["item"]["owner"]["display_name"] == "Alice"
    assert velo["date_debut"] == "2026-09-01"
    assert velo["date_fin"] == "2026-09-05"
    assert velo["statut"] == "active"
    assert par_id[tente.id]["item"]["owner"]["display_name"] == "Carol"
    assert par_id[tente.id]["statut"] == "terminee"


def test_ac_01_2_la_reservation_d_un_autre_n_apparait_pas(
    client_bob: TestClient, db: Session, reservation_bob: Reservation, item_velo: Item, carol: User
) -> None:
    de_carol = _reserver(db, item_velo, carol, date(2026, 11, 1))

    response = client_bob.get("/reservations")

    assert de_carol.id not in _ids(response)


def test_ac_01_3_aucun_emprunt(client_carol: TestClient, reservation_bob: Reservation) -> None:
    response = client_carol.get("/reservations")

    assert response.status_code == 200
    assert response.json() == []


# --- US-02 : prêts de mes objets ---


def test_ac_02_1_prets_de_mes_objets_avec_emprunteur(
    client_alice: TestClient, db: Session, reservation_bob: Reservation, item_velo: Item, carol: User
) -> None:
    de_carol = _reserver(db, item_velo, carol, date(2026, 11, 1))

    response = client_alice.get("/reservations")

    emprunteurs = {r["id"]: r["borrower"]["display_name"] for r in response.json()}
    assert emprunteurs == {reservation_bob.id: "Bob", de_carol.id: "Carol"}


def test_ac_02_2_mon_emprunt_chez_un_autre_est_un_emprunt(
    client_alice: TestClient, db: Session, item_tente: Item, alice: User, carol: User
) -> None:
    tente = _reserver(db, item_tente, alice, date(2026, 10, 1))

    [vue] = client_alice.get("/reservations").json()

    # Le frontend range la ligne avec ces deux champs : objet de Carol, emprunté par Alice
    assert vue["id"] == tente.id
    assert vue["item"]["owner"]["id"] == carol.id
    assert vue["borrower"]["id"] == alice.id


def test_ac_02_3_un_pret_entre_deux_autres_n_apparait_pas(
    client_alice: TestClient, db: Session, item_tente: Item, bob: User
) -> None:
    _reserver(db, item_tente, bob, date(2026, 10, 1))

    response = client_alice.get("/reservations")

    assert response.json() == []


def test_ac_02_4_aucun_pret(
    client_alice: TestClient, db: Session, item_velo: Item, item_tente: Item, alice: User
) -> None:
    # Alice a un objet, jamais réservé, et un emprunt : seul l'emprunt revient
    tente = _reserver(db, item_tente, alice, date(2026, 10, 1))

    response = client_alice.get("/reservations")

    assert response.status_code == 200
    assert _ids(response) == {tente.id}


# --- US-03 : filtre par statut ---


def test_ac_03_1_filtre_en_cours(
    client_bob: TestClient, trois_emprunts_de_bob: dict[str, Reservation]
) -> None:
    response = client_bob.get("/reservations", params={"statut": "active"})

    assert response.status_code == 200
    assert _ids(response) == {trois_emprunts_de_bob["active"].id}


def test_ac_03_2_sans_filtre_tout_est_renvoye(
    client_bob: TestClient, trois_emprunts_de_bob: dict[str, Reservation]
) -> None:
    response = client_bob.get("/reservations")

    assert _ids(response) == {r.id for r in trois_emprunts_de_bob.values()}


def test_ac_03_3_filtre_inconnu_refuse(client_bob: TestClient) -> None:
    response = client_bob.get("/reservations", params={"statut": "perdue"})

    assert response.status_code == 422


def test_ac_03_4_filtre_sans_resultat(client_bob: TestClient, reservation_bob: Reservation) -> None:
    response = client_bob.get("/reservations", params={"statut": "terminee"})

    assert response.status_code == 200
    assert response.json() == []


# --- Ordre et avis ---


def test_actives_d_abord_puis_historique_du_plus_recent(
    client_bob: TestClient, db: Session, item_velo: Item, bob: User
) -> None:
    passee_ancienne = _reserver(db, item_velo, bob, date(2026, 3, 1), "terminee")
    active_lointaine = _reserver(db, item_velo, bob, date(2026, 12, 1))
    passee_recente = _reserver(db, item_velo, bob, date(2026, 6, 1), "annulee")
    active_proche = _reserver(db, item_velo, bob, date(2026, 9, 1))

    response = client_bob.get("/reservations")

    assert [r["id"] for r in response.json()] == [
        active_proche.id, active_lointaine.id, passee_recente.id, passee_ancienne.id,
    ]


def test_avis_laisse_indique_sur_la_reservation(
    client_bob: TestClient, db: Session, pret_termine: Reservation, item_tente: Item, bob: User
) -> None:
    sans_avis = _reserver(db, item_tente, bob, date(2026, 8, 1), "terminee")
    db.add(Avis(reservation_id=pret_termine.id, note=5))
    db.flush()

    avis_laisse = {r["id"]: r["avis_laisse"] for r in client_bob.get("/reservations").json()}

    assert avis_laisse == {pret_termine.id: True, sans_avis.id: False}
