from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.user import OwnerRead


class AvisCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # strict : refuse 3.5, "4" et true, pas seulement les valeurs hors bornes
    note: int = Field(ge=1, le=5, strict=True)
    commentaire: str | None = Field(default=None, max_length=1000)

    @field_validator("commentaire")
    @classmethod
    def commentaire_vide_en_none(cls, valeur: str | None) -> str | None:
        # Comme le frontend : un commentaire vide ou fait d'espaces n'est pas un commentaire
        return valeur.strip() or None if valeur is not None else None


class AvisPublicRead(BaseModel):
    """Avis tel que le voit tout le monde. Pas de reservation_id : avec le nom de l'auteur,
    il dirait qui a emprunté sur quel créneau."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    note: int
    commentaire: str | None
    auteur: OwnerRead
    created_at: datetime


class AvisRead(AvisPublicRead):
    """Réponse à la création, vue seulement par l'auteur."""

    reservation_id: int


class ReputationRead(BaseModel):
    item_id: int
    nombre_avis: int
    note_moyenne: float | None  # None sans avis : pas de 0/5 trompeur
    avis: list[AvisPublicRead]
