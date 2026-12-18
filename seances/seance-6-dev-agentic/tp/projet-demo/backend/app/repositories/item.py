from sqlalchemy import exists, select
from sqlalchemy.orm import Session, selectinload

from app.models.item import Item
from app.models.reservation import Reservation


class ItemRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, item_id: int) -> Item | None:
        return self.db.get(Item, item_id)

    def list(
        self, *, skip: int = 0, limit: int = 20, q: str | None = None, disponible: bool | None = None
    ) -> list[Item]:
        # selectinload : les propriétaires en une seule requête (sinon N+1 à la sérialisation de ItemRead.owner)
        stmt = select(Item).options(selectinload(Item.owner))
        if q:
            # % et _ cherchés tels quels (sinon « _ » renvoie tous les objets) ; valeur paramétrée
            motif = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            stmt = stmt.where(Item.titre.ilike(f"%{motif}%", escape="\\"))
        if disponible is not None:
            stmt = stmt.where(Item.disponible == disponible)
        stmt = stmt.order_by(Item.id).offset(skip).limit(limit)
        return list(self.db.scalars(stmt))

    def a_une_reservation_active(self, item_id: int) -> bool:
        stmt = select(
            exists().where(Reservation.item_id == item_id, Reservation.statut == "active")
        )
        return bool(self.db.scalar(stmt))

    def add(self, item: Item) -> Item:
        self.db.add(item)
        self.db.flush()
        self.db.refresh(item)
        return item

    def delete(self, item: Item) -> None:
        self.db.delete(item)
        self.db.flush()
