from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.user import OwnerRead

StatutReservation = Literal["active", "annulee", "terminee"]


class ReservationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_id: int = Field(ge=1)
    date_debut: date
    date_fin: date = Field(description="Strictement postérieure à date_debut.")

    @model_validator(mode="after")
    def check_dates(self) -> "ReservationCreate":
        if self.date_fin <= self.date_debut:
            raise ValueError("date_fin doit être postérieure à date_debut")
        return self


class ReservationUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # annulee : emprunteur ou prêteur ; terminee : prêteur seulement (vérifié dans le service)
    statut: Literal["annulee", "terminee"]


class ItemResumeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titre: str
    owner: OwnerRead


class ReservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    item: ItemResumeRead  # de quoi afficher la ligne sans rappeler l'API pour chaque objet
    # Les deux à None pour un tiers : il voit le créneau, pas qui l'a pris
    borrower_id: int | None
    borrower: OwnerRead | None
    date_debut: date
    date_fin: date
    statut: StatutReservation
    # None pour un tiers aussi : croisé avec les avis publics signés, il désignerait l'emprunteur
    avis_laisse: bool | None
