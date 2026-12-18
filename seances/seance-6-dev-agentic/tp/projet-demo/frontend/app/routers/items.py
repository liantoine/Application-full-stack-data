from typing import Annotated, Any
from urllib.parse import urlencode

from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from app.api_client import ApiError, api_client
from app.auth import Token
from app.templating import templates

router = APIRouter()

PAR_PAGE = 10
PAGE_MAX = 10_000  # reste sous la borne de skip de l'API (1 000 000)
RECHERCHE_MAX = 100  # même limite que l'API


@router.get("/items", response_class=HTMLResponse)
def list_items_page(
    request: Request,
    q: str = "",
    disponible_brut: str = Query("", alias="disponible"),
    page_brute: str = Query("1", alias="page"),
) -> HTMLResponse:
    # disponible et page lus comme du texte : une adresse modifiée à la main (page=abc)
    # donne la première page sans filtre, pas un 422 en JSON
    q = q.strip()
    disponible = disponible_brut == "true"  # la valeur envoyée par la case
    try:
        page = min(max(int(page_brute), 1), PAGE_MAX)
    except ValueError:
        page = 1
    # Case non cochée : on ne filtre pas (et pas "seulement les indisponibles").
    # On demande un objet de plus que la page : s'il revient, il y a une page suivante.
    try:
        items = api_client.list_items(
            skip=(page - 1) * PAR_PAGE,
            limit=PAR_PAGE + 1,
            q=q or None,
            disponible=True if disponible else None,
        )
    except ApiError as exc:
        # Seul un refus de la recherche a un message dédié ; le reste va au gestionnaire global
        if exc.status_code != 422 or not _vise_la_recherche(exc):
            raise
        return templates.TemplateResponse(
            request,
            "erreur.html",
            {"message": f"La recherche ne doit pas dépasser {RECHERCHE_MAX} caractères."},
            status_code=422,
        )

    def lien_page(numero: int) -> str:
        # Garde la recherche et le filtre d'une page à l'autre
        params = {"q": q, "disponible": "true" if disponible else "", "page": numero if numero > 1 else ""}
        query = urlencode({cle: valeur for cle, valeur in params.items() if valeur})
        return f"/items?{query}" if query else "/items"

    return templates.TemplateResponse(
        request,
        "items/list.html",
        {
            "items": items[:PAR_PAGE],
            "q": q,
            "disponible": disponible,
            "page": page,
            "lien_precedent": lien_page(page - 1) if page > 1 else None,
            "lien_suivant": lien_page(page + 1) if len(items) > PAR_PAGE and page < PAGE_MAX else None,
            "recherche_max": RECHERCHE_MAX,
        },
    )


def _vise_la_recherche(exc: ApiError) -> bool:
    return isinstance(exc.detail, list) and any(
        erreur.get("loc") == ["query", "q"] for erreur in exc.detail
    )


# Avant /items/{item_id}, sinon "new" est lu comme un item_id
@router.get("/items/new", response_class=HTMLResponse)
def new_item_page(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "items/form.html", {"saisie": {"disponible": True}})


@router.post("/items")
def create_item(
    request: Request,
    token: Token,
    titre: Annotated[str, Form()],
    tarif_jour: Annotated[float, Form()],
    description: Annotated[str, Form()] = "",
    disponible: Annotated[bool, Form()] = False,  # case non cochée : rien n'est envoyé
) -> Response:
    data = {
        "titre": titre,
        "description": description or None,
        "tarif_jour": tarif_jour,
        "disponible": disponible,
    }
    try:
        item = api_client.create_item(token, data)
    except ApiError as exc:
        if exc.status_code != 422:
            raise
        return templates.TemplateResponse(
            request,
            "items/form.html",
            {"erreurs": exc.messages(), "saisie": {**data, "description": description}},
            status_code=422,
        )
    return RedirectResponse(f"/items/{item['id']}", status_code=303)


def _annonce_du_proprietaire(item_id: int, token: str | None) -> dict[str, Any]:
    """L'annonce, si l'utilisateur connecté en est le propriétaire.

    Sans jeton, me() lève un 401 (renvoi vers la connexion) ; sinon 404 ou 403 via le
    gestionnaire global. Ne sert qu'à l'affichage : le backend revérifie à l'envoi.
    """
    moi = api_client.me(token)
    item = api_client.get_item(item_id)
    if item["owner_id"] != moi["id"]:
        raise ApiError(403, "Vous n'êtes pas le propriétaire de ce matériel")
    return item


def _formulaire_modification(
    request: Request, item_id: int, saisie: dict[str, Any], erreurs: list[str] | None = None,
    status_code: int = 200,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request,
        "items/form.html",
        {
            "titre_page": "Modifier l'annonce",
            "action": f"/items/{item_id}/modifier",
            "bouton": "Enregistrer",
            "retour": f"/items/{item_id}",
            "saisie": saisie,
            "erreurs": erreurs,
        },
        status_code=status_code,
    )


@router.get("/items/{item_id}/modifier", response_class=HTMLResponse)
def edit_item_page(request: Request, item_id: int, token: Token) -> HTMLResponse:
    return _formulaire_modification(request, item_id, _annonce_du_proprietaire(item_id, token))


@router.post("/items/{item_id}/modifier")
def update_item(
    request: Request,
    item_id: int,
    token: Token,
    titre: Annotated[str, Form()],
    tarif_jour: Annotated[str, Form()],
    description: Annotated[str, Form()] = "",
    disponible: Annotated[bool, Form()] = False,  # case décochée : rien n'est envoyé -> False
) -> Response:
    # Tous les champs sont envoyés : description vide = effacée, case décochée = indisponible.
    # Tarif transmis comme texte : l'API le valide (vide ou 0 -> 422 réaffiché)
    data = {
        "titre": titre,
        "description": description.strip() or None,
        "tarif_jour": tarif_jour,
        "disponible": disponible,
    }
    try:
        api_client.update_item(token, item_id, data)
    except ApiError as exc:
        if exc.status_code != 422:
            raise
        # L'API valide le corps avant de vérifier l'annonce : un tiers ou une annonce absente
        # recevraient le formulaire. On revérifie, 403 et 404 vont au gestionnaire global.
        _annonce_du_proprietaire(item_id, token)
        saisie = {**data, "description": description}
        return _formulaire_modification(request, item_id, saisie, exc.messages(), status_code=422)
    return RedirectResponse(f"/items/{item_id}?modification=ok", status_code=303)


@router.get("/items/{item_id}/supprimer", response_class=HTMLResponse)
def delete_item_page(request: Request, item_id: int, token: Token) -> HTMLResponse:
    item = _annonce_du_proprietaire(item_id, token)
    return templates.TemplateResponse(request, "items/supprimer.html", {"item": item})


@router.post("/items/{item_id}/supprimer")
def delete_item(request: Request, item_id: int, token: Token) -> Response:
    try:
        api_client.delete_item(token, item_id)
    except ApiError as exc:
        if exc.status_code != 409:  # 409 : réservation active ; 403 et 404 vont au gestionnaire global
            raise
        return templates.TemplateResponse(
            request,
            "items/supprimer.html",
            {"item": api_client.get_item(item_id), "erreur": exc.detail},
            status_code=409,
        )
    return RedirectResponse("/items?suppression=ok", status_code=303)


def contexte_annonce(item_id: int, token: str | None) -> dict[str, Any]:
    """Données de la page annonce, partagées avec les formulaires qui la réaffichent en erreur."""
    contexte: dict[str, Any] = {
        "item": api_client.get_item(item_id),
        "reputation": api_client.get_reputation(item_id),
        "reservations": None,
        "moi": None,
    }
    if token:
        # Un jeton expiré lève un 401 : le gestionnaire global renvoie vers la connexion
        contexte["reservations"] = api_client.list_reservations(token, item_id)
        # Sert seulement à choisir les boutons affichés : le backend revérifie chaque action
        contexte["moi"] = api_client.me(token)
    return contexte


@router.get("/items/{item_id}", response_class=HTMLResponse)
def item_detail_page(request: Request, item_id: int, token: Token) -> HTMLResponse:
    return templates.TemplateResponse(request, "items/detail.html", contexte_annonce(item_id, token))
