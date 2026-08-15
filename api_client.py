from typing import Any

import requests


class MyITDeskAPIError(RuntimeError):
    pass


class MyITDeskClient:
    def __init__(self, base_url: str, token: str, timeout: float = 10.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Token {token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": "myit-desk-telegram-bot/1.0",
            }
        )

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            response = self.session.request(
                method,
                f"{self.base_url}{path}",
                timeout=self.timeout,
                **kwargs,
            )
            response.raise_for_status()
        except requests.RequestException as exc:
            raise MyITDeskAPIError(f"MyIT Desk API request failed: {exc}") from exc

        if response.status_code == 204:
            return None

        try:
            return response.json()
        except ValueError as exc:
            raise MyITDeskAPIError("MyIT Desk API returned invalid JSON") from exc

    def list_tasks(self, scope: str = "active") -> list[dict[str, Any]]:
        payload = self._request("GET", "/api/v1/tasks/", params={"scope": scope})
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict) and isinstance(payload.get("results"), list):
            return payload["results"]
        raise MyITDeskAPIError("Unexpected task list response")

    def create_task(
        self,
        title: str,
        kind: str,
        priority: str,
        due: str | None = None,
    ) -> dict[str, Any]:
        data: dict[str, Any] = {
            "title": title,
            "kind": kind,
            "priority": priority,
        }
        if due:
            data["due"] = due

        payload = self._request("POST", "/api/v1/tasks/", json=data)
        if not isinstance(payload, dict):
            raise MyITDeskAPIError("Unexpected create task response")
        return payload

    def complete_task(self, task_id: int) -> dict[str, Any]:
        payload = self._request(
            "PATCH",
            f"/api/v1/tasks/{task_id}/",
            json={"status": "completed"},
        )
        if not isinstance(payload, dict):
            raise MyITDeskAPIError("Unexpected complete task response")
        return payload
