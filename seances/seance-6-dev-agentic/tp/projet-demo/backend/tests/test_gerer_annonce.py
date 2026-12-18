"""Modifier et supprimer son annonce (feature gerer-annonce), côté API."""

from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Avis, Item, Reservation, User

# --- US-01 : modifier son annonce ---


def test_ac_01_3_modification_enregistree(client_alice: TestClient, item_velo: Item) -> None:
    response = client_alice.patch(
        f"/items/{item_velo.id}", json={"tarif_jour": "9.50", "disponible": False}
    )

    assert response.status_code == 200
    item = client_alice.get(f"/items/{item_velo.id}").json()
    assert item["tarif_jour"] == "9.50"
    assert item["disponible"] is False
    assert item["titre"] == "Vélo de ville"  # champ non envoyé : inchangé


def test_ac_01_4_description_videe(client_alice: TestClient, db: Session, item_velo: Item) -> None:
    item_velo.description = "Freins neufs"
    db.flush()

    response = client_alice.patch(f"/items/{item_velo.id}", json={"description": None})

    assert response.status_code == 200
    assert response.json()["description"] is None


def test_ac_01_5_modification_invalide_refusee(client_alice: TestClient, item_velo: Item) -> None:
    for corps in ({"titre": "Vé"}, {"tarif_jour": "0"}):
        response = client_alice.patch(f"/items/{item_velo.id}", json=corps)

        assert response.status_code == 422
    item = client_alice.get(f"/items/{item_velo.id}").json()
    assert (item["titre"], item["tarif_jour"]) == ("Vélo de ville", "8.50")


# --- US-02 : supprimer son annonce ---


def test_ac_02_3_suppression_refusee_si_reservation_active(
    client_alice: TestClient, item_velo: Item, reservation_bob: Reservation
) -> None:
    response = client_alice.delete(f"/items/{item_velo.id}")

    assert response.status_code == 409
    assert "réservations actives" in response.json()["detail"]
    assert client_alice.get(f"/items/{item_velo.id}").status_code == 200
    assert client_alice.get(f"/reservations/{reservation_bob.id}").status_code == 200


def test_ac_02_4_suppression_avec_historique(
    client_alice: TestClient, db: Session, item_velo: Item, bob: User
) -> None:
    annulee = Reservation(
        item_id=item_velo.id, borrower_id=bob.id, statut="annulee",
        date_debut=date(2026, 6, 1), date_fin=date(2026, 6, 3),
    )
    terminee = Reservation(
        item_id=item_velo.id, borrower_id=bob.id, statut="terminee",
        date_debut=date(2026, 7, 1), date_fin=date(2026, 7, 3),
    )
    db.add_all([annulee, terminee])
    db.flush()
    db.add(Avis(reservation_id=terminee.id, note=5))
    db.flush()
    ids = (annulee.id, terminee.id)

    response = client_alice.delete(f"/items/{item_velo.id}")

    assert response.status_code == 204
    db.expire_all()
    assert db.get(Item, item_velo.id) is None
    assert all(db.get(Reservation, id_) is None for id_ in ids)
    assert db.query(Avis).count() == 0


def test_ac_02_5_un_tiers_ne_peut_pas_supprimer(
    client_bob: TestClient, item_velo: Item, reservation_bob: Reservation
) -> None:
    # 403 même si l'objet a une réservation active : le refus ne dit rien des réservations
    response = client_bob.delete(f"/items/{item_velo.id}")

    assert response.status_code == 403
    assert client_bob.get(f"/items/{item_velo.id}").status_code == 200


def test_ac_02_6_seconde_suppression_introuvable(client_alice: TestClient, item_velo: Item) -> None:
    assert client_alice.delete(f"/items/{item_velo.id}").status_code == 204

    response = client_alice.delete(f"/items/{item_velo.id}")

    assert response.status_code == 404
