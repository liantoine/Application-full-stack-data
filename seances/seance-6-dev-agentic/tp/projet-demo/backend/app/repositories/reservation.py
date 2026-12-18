from datetime import date

from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.item import Item
from app.models.reservation import Reservation


class ReservationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, reservation_id: int) -> Reservation | None:
        return self.db.get(Reservation, reservation_id)

    def list_par_item(self, item_id: int, *, skip: int = 0, limit: int = 20) -> list[Reservation]:
        stmt = select(Reservation).where(Reservation.item_id == item_id)
        return self._executer(stmt, skip, limit)

    def list_pour(self, user_id: int, *, skip: int = 0, limit: int = 20) -> list[Reservation]:
        # Celles que j'emprunte et celles faites sur mes objets
        stmt = (
            select(Reservation)
            .join(Reservation.item)
            .where(or_(Reservation.borrower_id == user_id, Item.owner_id == user_id))
        )
        return self._executer(stmt, skip, limit)

    def _executer(self, stmt: Select, skip: int, limit: int) -> list[Reservation]:
        # L'item sert au contrôle de visibilité : chargé en une requête, pas une par ligne
        stmt = (
            stmt.options(selectinload(Reservation.item))
            .order_by(Reservation.date_debut, Reservation.id)
            .offset(skip)
            .limit(limit)
        )
        return list(self.db.scalars(stmt))

    def find_chevauchements(self, item_id: int, debut: date, fin: date) -> list[Reservation]:
        # Pas de conflit si l'existante finit avant (ou le jour où) la demandée commence,
        # ou commence après (ou le jour où) elle finit. Conflit = la négation des deux.
        # Jointif (fin existante == début demandé) : pas de conflit.
        stmt = select(Reservation).where(
            Reservation.item_id == item_id,
            Reservation.statut == "active",
            Reservation.date_debut < fin,
            Reservation.date_fin > debut,
        )
        return list(self.db.scalars(stmt))

    def add(self, reservation: Reservation) -> Reservation:
        self.db.add(reservation)
        self.db.flush()
        self.db.refresh(reservation)
        return reservation
