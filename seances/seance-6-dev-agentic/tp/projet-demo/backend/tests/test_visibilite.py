"""US-05 : un utilisateur ne voit pas ce que les autres empruntent.

Alice possède `item_velo`, Carol possède `item_tente`, Bob emprunte le vélo (`reservation_bob`).
"""

from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Avis, Item, Reservation, User


def _reserver(db: Session, item: Item, emprunteur: User, mois: int, statut: str = "active") -> Reservation:
    reservation = Reservation(
        item_id=item.id, borrower_id=emprunteur.id,
        date_debut=date(2026, mois, 10), date_fin=date(2026, mois, 12), statut=statut,
    )
    db.add(reservation)
    db.flush()
    return reservation


def test_ac_05_1_la_liste_sans_objet_ne_montre_que_mes_reservations(
    client_carol: TestClient, db: Session, reservation_bob: Reservation,
    item_tente: Item, item_velo: Item, alice: User, carol: User,
) -> None:
    chez_carol = _reserver(db, item_tente, alice, mois=10)  # sur un objet de Carol
    par_carol = _reserver(db, item_velo, carol, mois=11)  # Carol emprunte

    response = client_carol.get("/reservations")

    assert response.status_code == 200
    assert {r["id"] for r in response.json()} == {chez_carol.id, par_carol.id}


def test_ac_05_2_un_tiers_ne_peut_pas_identifier_l_emprunteur(
    client_carol: TestClient, reservation_bob: Reservation, item_velo: Item, alice: User
) -> None:
    response = client_carol.get("/reservations", params={"item_id": item_velo.id})

    assert response.status_code == 200
    # Réponse complète comparée : un champ ajouté plus tard sans masquage ferait échouer le test
    assert response.json() == [{
        "id": reservation_bob.id,
        "item_id": item_velo.id,
        "item": {
            "id": item_velo.id,
            "titre": "Vélo de ville",
            "owner": {"id": alice.id, "display_name": "Alice"},
        },
        "borrower_id": None,
        "borrower": None,
        "date_debut": "2026-09-01",
        "date_fin": "2026-09-05",
        "statut": "active",
        "avis_laisse": None,
    }]
    assert "Bob" not in response.text


def test_ac_05_2_la_reputation_ne_relie_pas_un_avis_a_une_reservation(
    client: TestClient, db: Session, pret_termine: Reservation, item_velo: Item
) -> None:
    db.add(Avis(reservation_id=pret_termine.id, note=4))
    db.flush()

    response = client.get(f"/items/{item_velo.id}/avis")

    [avis] = response.json()["avis"]
    assert "reservation_id" not in avis


def test_ac_05_2_un_tiers_ne_sait_pas_quel_pret_a_recu_un_avis(
    client_carol: TestClient, db: Session, pret_termine: Reservation, item_velo: Item
) -> None:
    db.add(Avis(reservation_id=pret_termine.id, note=4))
    db.flush()

    [vue] = client_carol.get("/reservations", params={"item_id": item_velo.id}).json()

    # Sinon : un seul prêt avec avis + un seul avis signé « Bob » = Bob a emprunté à ces dates
    assert vue["avis_laisse"] is None


@pytest.mark.parametrize("nom_client", ["client_alice", "client_bob"])
def test_ac_05_3_emprunteur_et_preteur_voient_l_emprunteur(
    request: pytest.FixtureRequest, nom_client: str,
    reservation_bob: Reservation, item_velo: Item, bob: User,
) -> None:
    client: TestClient = request.getfixturevalue(nom_client)

    response = client.get("/reservations", params={"item_id": item_velo.id})

    [vue] = response.json()
    assert vue["borrower_id"] == bob.id
    assert vue["borrower"] == {"id": bob.id, "display_name": "Bob"}


def test_ac_05_3_le_masquage_ne_modifie_pas_la_base(
    client_carol: TestClient, db: Session, reservation_bob: Reservation, item_velo: Item, bob: User
) -> None:
    client_carol.get("/reservations", params={"item_id": item_velo.id})

    db.expire_all()
    assert db.get(Reservation, reservation_bob.id).borrower_id == bob.id


def test_ac_05_4_detail_refuse_a_un_tiers_comme_introuvable(
    client_carol: TestClient, reservation_bob: Reservation
) -> None:
    response = client_carol.get(f"/reservations/{reservation_bob.id}")
    inexistante = client_carol.get("/reservations/999999")

    assert response.status_code == inexistante.status_code == 404
    # Même message, au numéro près : rien ne distingue « existe mais pas à toi »
    assert response.json()["detail"] == f"Réservation {reservation_bob.id} introuvable"
    assert inexistante.json()["detail"] == "Réservation 999999 introuvable"


@pytest.mark.parametrize("nom_client", ["client_alice", "client_bob"])
def test_ac_05_5_detail_visible_par_emprunteur_et_preteur(
    request: pytest.FixtureRequest, nom_client: str, reservation_bob: Reservation, bob: User
) -> None:
    client: TestClient = request.getfixturevalue(nom_client)

    response = client.get(f"/reservations/{reservation_bob.id}")

    assert response.status_code == 200
    assert response.json()["id"] == reservation_bob.id
    assert response.json()["borrower_id"] == bob.id


def test_ac_05_6_detail_d_une_reservation_inexistante(client_bob: TestClient) -> None:
    response = client_bob.get("/reservations/999999")

    assert response.status_code == 404
