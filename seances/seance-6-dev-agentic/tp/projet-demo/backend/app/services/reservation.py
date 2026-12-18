from datetime import date

from app.core.exceptions import AccesRefuse, ConflitMetier, RessourceIntrouvable
from app.models.reservation import Reservation
from app.repositories.item import ItemRepository
from app.repositories.reservation import ReservationRepository
from app.schemas.reservation import ReservationRead, StatutReservation


def est_partie(reservation: Reservation, user_id: int) -> bool:
    """L'emprunteur et le propriétaire de l'item voient la réservation en entier."""
    return user_id in (reservation.borrower_id, reservation.item.owner_id)


class ReservationService:
    def __init__(self, reservations: ReservationRepository, items: ItemRepository) -> None:
        self.reservations = reservations
        self.items = items

    def lister(
        self,
        *,
        current_user_id: int,
        item_id: int | None = None,
        statut: StatutReservation | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[ReservationRead]:
        filtres = {"statut": statut, "skip": skip, "limit": limit}
        if item_id is None:
            reservations = self.reservations.list_pour(current_user_id, **filtres)
        else:
            # Tout le monde voit les créneaux pris d'un objet, pour choisir le sien
            reservations = self.reservations.list_par_item(item_id, **filtres)
        return [self._vue(r, current_user_id) for r in reservations]

    def _vue(self, reservation: Reservation, current_user_id: int) -> ReservationRead:
        # On vide la copie Pydantic, jamais l'objet SQLAlchemy (il serait enregistré au commit)
        vue = ReservationRead.model_validate(reservation)
        if not est_partie(reservation, current_user_id):
            vue = vue.model_copy(update={"borrower_id": None, "borrower": None, "avis_laisse": None})
        return vue

    def obtenir(self, reservation_id: int) -> Reservation:
        reservation = self.reservations.get(reservation_id)
        if reservation is None:
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        return reservation

    def obtenir_pour(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        reservation = self.reservations.get(reservation_id)
        # Même erreur qu'un numéro qui n'existe pas : un 403 confirmerait qu'elle existe
        if reservation is None or not est_partie(reservation, current_user_id):
            raise RessourceIntrouvable(f"Réservation {reservation_id} introuvable")
        return reservation

    def creer(self, *, item_id: int, borrower_id: int, debut: date, fin: date) -> Reservation:
        item = self.items.get(item_id)
        if item is None:
            raise RessourceIntrouvable(f"Item {item_id} introuvable")
        if not item.disponible:
            raise ConflitMetier("Ce matériel n'est pas disponible")
        if self.reservations.find_chevauchements(item_id, debut, fin):
            raise ConflitMetier("Ce créneau est déjà réservé")
        return self.reservations.add(
            Reservation(item_id=item_id, borrower_id=borrower_id,
                        date_debut=debut, date_fin=fin, statut="active")
        )

    def annuler(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        reservation = self.obtenir(reservation_id)
        # Autorisé à l'emprunteur et au propriétaire de l'item
        if not est_partie(reservation, current_user_id):
            raise AccesRefuse("Vous ne pouvez pas annuler cette réservation")
        if reservation.statut != "active":
            raise ConflitMetier(f"Réservation {reservation_id} déjà {reservation.statut}")
        reservation.statut = "annulee"
        return self.reservations.add(reservation)

    def cloturer(self, reservation_id: int, *, current_user_id: int) -> Reservation:
        reservation = self.obtenir(reservation_id)
        # Seul le prêteur sait si le matériel est rendu
        if current_user_id != reservation.item.owner_id:
            raise AccesRefuse("Seul le propriétaire du matériel peut clôturer ce prêt")
        if reservation.statut != "active":
            raise ConflitMetier(f"Réservation {reservation_id} déjà {reservation.statut}")
        reservation.statut = "terminee"
        return self.reservations.add(reservation)

    def changer_statut(self, reservation_id: int, statut: str, *, current_user_id: int) -> Reservation:
        actions = {"annulee": self.annuler, "terminee": self.cloturer}
        if statut not in actions:  # le schéma filtre déjà ; garde-fou si un statut y est ajouté
            raise ValueError(f"Changement de statut non géré : {statut}")
        return actions[statut](reservation_id, current_user_id=current_user_id)
