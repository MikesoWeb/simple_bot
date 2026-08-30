from time import perf_counter
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class MyITDeskAPIError(RuntimeError):
    pass


class MyITDeskClient:
    def __init__(
        self,
        base_url: str,
        token: str,
        timeout: float = 10.0,
        max_retries: int = 2,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Token {token}",
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": "myit-desk-telegram-bot/1.1",
            }
        )
        retry_policy = Retry(
            total=max_retries,
            connect=max_retries,
            read=max_retries,
            status=max_retries,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
            respect_retry_after_header=True,
        )
        self.session.mount("https://", HTTPAdapter(max_retries=retry_policy))
        self.session.mount("http://", HTTPAdapter(max_retries=retry_policy))

    def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            response = self.session.request(
                method,
                f"{self.base_url}{path}",
                timeout=self.timeout,
                **kwargs,
            )
            response.raise_for_status()
        except requests.Timeout as exc:
            raise MyITDeskAPIError("MyIT Desk API не ответил вовремя") from exc
        except requests.ConnectionError as exc:
            raise MyITDeskAPIError("Нет соединения с MyIT Desk API") from exc
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else "unknown"
            raise MyITDeskAPIError(f"MyIT Desk API вернул ошибку {status}") from exc
        except requests.RequestException as exc:
            raise MyITDeskAPIError("Ошибка запроса к MyIT Desk API") from exc

        if response.status_code == 204:
            return None
        try:
            return response.json()
        except ValueError as exc:
            raise MyITDeskAPIError("MyIT Desk API вернул некорректный JSON") from exc

    def list_tasks(self, scope: str = "active") -> list[dict[str, Any]]:
        payload = self._request("GET", "/api/v1/tasks/", params={"scope": scope})
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict) and isinstance(payload.get("results"), list):
            return payload["results"]
        raise MyITDeskAPIError("Неожиданный формат списка задач")

    def health_check(self) -> int:
        started = perf_counter()
        self._request("GET", "/api/v1/health/")
        return round((perf_counter() - started) * 1000)

    def create_task(self, title: str, kind: str, priority: str, due: str | None = None) -> dict[str, Any]:
        data: dict[str, Any] = {"title": title, "kind": kind, "priority": priority}
        if due:
            data["due"] = due
        payload = self._request("POST", "/api/v1/tasks/", json=data)
        if not isinstance(payload, dict):
            raise MyITDeskAPIError("Неожиданный ответ при создании задачи")
        return payload

    def complete_task(self, task_id: int) -> dict[str, Any]:
        payload = self._request("PATCH", f"/api/v1/tasks/{task_id}/", json={"status": "completed"})
        if not isinstance(payload, dict):
            raise MyITDeskAPIError("Неожиданный ответ при завершении задачи")
        return payload
