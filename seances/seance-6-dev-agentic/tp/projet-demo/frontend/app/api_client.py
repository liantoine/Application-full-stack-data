import os
from datetime import date
from typing import Any

import httpx


class ApiError(Exception):
    """Erreur renvoyée par le backend, ou backend injoignable."""

    def __init__(self, status_code: int, detail: Any) -> None:
        super().__init__(f"{status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail

    def messages(self) -> list[str]:
        # 422 de FastAPI : detail est une liste d'erreurs {loc, msg, ...}, une par champ
        if isinstance(self.detail, list):
            messages = []
            for erreur in self.detail:
                champ = erreur.get("loc", [])[-1:]
                msg = erreur.get("msg", "").removeprefix("Value error, ")
                if champ and champ[0] != "body":
                    messages.append(f"{champ[0]} : {msg}")
                else:
                    messages.append(msg)
            return messages
        return [str(self.detail)]


class ApiClient:
    """Porte d'entrée unique du frontend vers l'API du backend."""

    def __init__(self, base_url: str, timeout: float = 10) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=timeout)

    # Le jeton est passé à chaque appel, jamais rangé dans l'instance (partagée par tous les utilisateurs)
    def _send(self, method: str, url: str, *, token: str | None = None, **kwargs: Any) -> Any:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            response = self._http.request(method, url, headers=headers, **kwargs)
        except httpx.RequestError as exc:
            raise ApiError(503, "Le service est momentanément indisponible.") from exc
        if response.is_error:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = response.text
            raise ApiError(response.status_code, detail)
        return response.json() if response.content else None

    def login(self, email: str, password: str) -> dict[str, Any]:
        # Formulaire OAuth2 : data= (encodé comme un formulaire), pas json=
        return self._send("POST", "/auth/login", data={"username": email, "password": password})

    def register(self, email: str, password: str, display_name: str) -> dict[str, Any]:
        return self._send(
            "POST",
            "/auth/register",
            json={"email": email, "password": password, "display_name": display_name},
        )

    def me(self, token: str | None) -> dict[str, Any]:
        return self._send("GET", "/auth/me", token=token)

    def list_items(
        self, skip: int = 0, limit: int = 20, q: str | None = None, disponible: bool | None = None
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {"skip": skip, "limit": limit}
        if q:
            params["q"] = q
        if disponible is not None:
            params["disponible"] = disponible
        return self._send("GET", "/items", params=params)

    def get_item(self, item_id: int) -> dict[str, Any]:
        return self._send("GET", f"/items/{item_id}")

    def create_item(self, token: str | None, data: dict[str, Any]) -> dict[str, Any]:
        return self._send("POST", "/items", token=token, json=data)

    def update_item(self, token: str | None, item_id: int, data: dict[str, Any]) -> dict[str, Any]:
        return self._send("PATCH", f"/items/{item_id}", token=token, json=data)

    def delete_item(self, token: str | None, item_id: int) -> None:
        self._send("DELETE", f"/items/{item_id}", token=token)

    def list_reservations(self, token: str | None, item_id: int) -> list[dict[str, Any]]:
        return self._send("GET", "/reservations", token=token, params={"item_id": item_id})

    def list_mes_reservations(self, token: str | None, statut: str | None = None) -> list[dict[str, Any]]:
        # Sans item_id : celles que j'emprunte et celles faites sur mes objets
        params: dict[str, Any] = {"limit": 100}
        if statut:
            params["statut"] = statut
        return self._send("GET", "/reservations", token=token, params=params)

    def create_reservation(
        self, token: str | None, item_id: int, date_debut: date, date_fin: date
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            "/reservations",
            token=token,
            json={"item_id": item_id, "date_debut": date_debut.isoformat(), "date_fin": date_fin.isoformat()},
        )

    def update_reservation(self, token: str | None, reservation_id: int, statut: str) -> dict[str, Any]:
        return self._send("PATCH", f"/reservations/{reservation_id}", token=token, json={"statut": statut})

    def get_reputation(self, item_id: int) -> dict[str, Any]:
        return self._send("GET", f"/items/{item_id}/avis")

    def create_avis(
        self, token: str | None, reservation_id: int, note: int | str, commentaire: str | None
    ) -> dict[str, Any]:
        return self._send(
            "POST",
            f"/reservations/{reservation_id}/avis",
            token=token,
            json={"note": note, "commentaire": commentaire},
        )


api_client = ApiClient(base_url=os.environ["API_BASE_URL"])
