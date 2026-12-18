from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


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


class ReservationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    item_id: int
    borrower_id: int | None  # None pour un tiers : il voit le créneau, pas qui l'a pris
    date_debut: date
    date_fin: date
    statut: Literal["active", "annulee", "terminee"]
    avis_laisse: bool
