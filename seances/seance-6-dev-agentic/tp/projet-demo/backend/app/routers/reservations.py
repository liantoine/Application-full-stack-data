from fastapi import APIRouter, Path, Query

from app.api.deps import CurrentUser, ReservationServiceDep
from app.models.reservation import Reservation
from app.schemas.reservation import (
    ReservationCreate, ReservationRead, ReservationUpdate, StatutReservation,
)

router = APIRouter(prefix="/reservations", tags=["reservations"])


@router.post("", response_model=ReservationRead, status_code=201)
def create_reservation(
    payload: ReservationCreate, current_user: CurrentUser, service: ReservationServiceDep
) -> Reservation:
    # L'emprunteur vient du jeton, jamais du corps
    return service.creer(
        item_id=payload.item_id,
        borrower_id=current_user.id,
        debut=payload.date_debut,
        fin=payload.date_fin,
    )


# Sans item_id : mes réservations (emprunteur ou propriétaire de l'objet).
# Avec item_id : les créneaux de l'objet, emprunteur masqué si je ne suis pas concerné.
@router.get("", response_model=list[ReservationRead])
def list_reservations(
    current_user: CurrentUser,
    service: ReservationServiceDep,
    item_id: int | None = Query(default=None, ge=1),
    statut: StatutReservation | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> list[ReservationRead]:
    return service.lister(
        current_user_id=current_user.id, item_id=item_id, statut=statut, skip=skip, limit=limit
    )


@router.get("/{reservation_id}", response_model=ReservationRead)
def get_reservation(
    current_user: CurrentUser, service: ReservationServiceDep, reservation_id: int = Path(ge=1)
) -> Reservation:
    return service.obtenir_pour(reservation_id, current_user_id=current_user.id)


# Changements possibles : statut -> "annulee" ou "terminee" (clôture du prêt)
@router.patch("/{reservation_id}", response_model=ReservationRead)
def update_reservation(
    payload: ReservationUpdate,
    current_user: CurrentUser,
    service: ReservationServiceDep,
    reservation_id: int = Path(ge=1),
) -> Reservation:
    return service.changer_statut(reservation_id, payload.statut, current_user_id=current_user.id)
