from datetime import date
from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.routers.auth import chemin_local
from app.routers.items import contexte_annonce
from app.templating import templates

router = APIRouter()

LIBELLES_STATUT = {"active": "en cours", "annulee": "annulée", "terminee": "terminée"}


def avec_param(chemin: str, **params: str) -> str:
    # Le chemin de retour peut déjà porter un filtre (?statut=active)
    separateur = "&" if "?" in chemin else "?"
    return chemin + separateur + urlencode(params)


@router.get("/mes-reservations", response_class=HTMLResponse)
def mes_reservations_page(request: Request, token: Token, statut: str = "") -> Response:
    # Sans jeton, l'API répond 401 : le gestionnaire global renvoie vers la connexion
    try:
        reservations = api_client.list_mes_reservations(token, statut or None)
    except ApiError as exc:
        if exc.status_code != 422:  # statut inconnu, validé par l'API seulement
            raise
        return templates.TemplateResponse(
            request, "erreur.html", {"message": "Filtre de statut invalide."}, status_code=422
        )
    moi = api_client.me(token)
    # Une seule liste côté API : la section dépend du propriétaire de l'objet
    emprunts = [r for r in reservations if r["item"]["owner"]["id"] != moi["id"]]
    prets = [r for r in reservations if r["item"]["owner"]["id"] == moi["id"]]
    return templates.TemplateResponse(
        request,
        "reservations/mes_reservations.html",
        {
            "emprunts": emprunts,
            "prets": prets,
            "statut": statut,
            "libelles": LIBELLES_STATUT,
            # Après une action, on revient sur la page avec le même filtre
            "retour": avec_param("/mes-reservations", statut=statut) if statut else request.url.path,
        },
    )


@router.post("/items/{item_id}/reservations")
def reserver(
    request: Request,
    item_id: int,
    token: Token,
    date_debut: Annotated[date, Form()],
    date_fin: Annotated[date, Form()],
) -> Response:
    try:
        api_client.create_reservation(token, item_id, date_debut, date_fin)
    except ApiError as exc:
        if exc.status_code not in (409, 422):  # 409 : créneau pris ou item indisponible
            raise
        return templates.TemplateResponse(
            request,
            "items/detail.html",
            {
                **contexte_annonce(item_id, token),
                "erreurs": exc.messages(),
                "saisie": {"date_debut": date_debut, "date_fin": date_fin},
            },
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}?reservation=ok", status_code=303)


# Un formulaire HTML ne fait pas de PATCH : on reçoit un POST et on appelle PATCH sur l'API.
# `retour` : page d'où vient l'action (annonce ou « Mes réservations »), chemin local seulement.
@router.post("/reservations/{reservation_id}")
def changer_statut(
    reservation_id: int,
    token: Token,
    statut: Annotated[str, Form()],
    retour: Annotated[str, Form()] = "",
) -> Response:
    retour = chemin_local(retour)
    try:
        api_client.update_reservation(token, reservation_id, statut)
    except ApiError as exc:
        if exc.status_code != 409:  # 409 : réservation déjà annulée ou terminée
            raise
        return RedirectResponse(avec_param(retour, erreur="conflit"), status_code=303)
    return RedirectResponse(avec_param(retour, action=statut), status_code=303)


@router.post("/reservations/{reservation_id}/avis")
def laisser_avis(
    request: Request,
    reservation_id: int,
    token: Token,
    item_id: Annotated[int, Form()],
    note: Annotated[str, Form()],
    commentaire: Annotated[str, Form()] = "",
) -> Response:
    # Note transmise telle quelle si ce n'est pas un entier : le backend renvoie le 422.
    # try plutôt que isdigit() : "²".isdigit() est vrai mais int("²") échoue (erreur 500)
    note_envoyee: int | str
    try:
        note_envoyee = int(note)
    except ValueError:
        note_envoyee = note
    try:
        api_client.create_avis(token, reservation_id, note_envoyee, commentaire.strip() or None)
    except ApiError as exc:
        if exc.status_code not in (409, 422):  # 409 : prêt pas terminé ou avis déjà laissé
            raise
        return templates.TemplateResponse(
            request,
            "items/detail.html",
            {
                **contexte_annonce(item_id, token),
                "erreurs_avis": exc.messages(),
                "saisie_avis": {"reservation_id": reservation_id, "note": note, "commentaire": commentaire},
            },
            status_code=exc.status_code,
        )
    return RedirectResponse(f"/items/{item_id}?avis=ok", status_code=303)
