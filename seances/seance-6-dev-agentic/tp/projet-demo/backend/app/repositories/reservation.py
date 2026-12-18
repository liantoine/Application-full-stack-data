from datetime import date

from sqlalchemy import Select, case, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.item import Item
from app.models.reservation import Reservation


class ReservationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, reservation_id: int) -> Reservation | None:
        return self.db.get(Reservation, reservation_id)

    def list_par_item(
        self, item_id: int, *, statut: str | None = None, skip: int = 0, limit: int = 20
    ) -> list[Reservation]:
        stmt = select(Reservation).where(Reservation.item_id == item_id)
        return self._executer(stmt, statut, skip, limit)

    def list_pour(
        self, user_id: int, *, statut: str | None = None, skip: int = 0, limit: int = 20
    ) -> list[Reservation]:
        # Celles que j'emprunte et celles faites sur mes objets
        stmt = (
            select(Reservation)
            .join(Reservation.item)
            .where(or_(Reservation.borrower_id == user_id, Item.owner_id == user_id))
        )
        return self._executer(stmt, statut, skip, limit)

    def _executer(self, stmt: Select, statut: str | None, skip: int, limit: int) -> list[Reservation]:
        if statut is not None:
            stmt = stmt.where(Reservation.statut == statut)
        active = Reservation.statut == "active"
        stmt = (
            # Objet, propriétaire, emprunteur et avis chargés en une requête chacun, pas par ligne
            stmt.options(
                selectinload(Reservation.item).selectinload(Item.owner),
                selectinload(Reservation.borrower),
                selectinload(Reservation.avis),
            )
            # Ce qui demande une action d'abord : actives de la plus proche à la plus lointaine,
            # puis l'historique du plus récent au plus ancien
            .order_by(
                case((active, 0), else_=1),
                case((active, Reservation.date_debut)),
                Reservation.date_debut.desc(),
                Reservation.id.desc(),
            )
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
