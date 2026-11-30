from __future__ import annotations

from typing import Callable, Optional

import requests

from app.config import ApiConfig


class MenuApiError(RuntimeError):
    def __init__(self, message: str, status_code: Optional[int] = None, body: Optional[str] = None):
        super().__init__(message)
        self.status_code = status_code
        self.body = body

    @property
    def is_conflict(self) -> bool:
        return self.status_code == 409 or "conflict" in (self.body or "").lower() or "modified meanwhile" in (self.body or "").lower()


class MenuApiService:
    def __init__(self, timeout: int = 30):
        self.timeout = timeout

    def fetch_menu(self, partner_id: str, menu_id: str, token: str) -> dict:
        url = ApiConfig.get_url(partner_id, menu_id)
        try:
            response = requests.get(url, headers=ApiConfig.headers(token), timeout=self.timeout)
        except requests.RequestException as exc:
            raise MenuApiError(f"GET {url} failed: {exc}") from exc

        if not response.ok:
            raise MenuApiError(f"GET {url} returned {response.status_code}", response.status_code, response.text[:2000])

        try:
            return response.json()
        except ValueError as exc:
            raise MenuApiError(f"GET {url} did not return valid JSON: {exc}") from exc

    def push_menu(self, payload: dict, token: str,
                  on_status: Optional[Callable[[str], None]] = None) -> requests.Response:
        url = ApiConfig.put_url()
        if on_status:
            on_status(f"Sending PUT {url} ...")
        try:
            response = requests.put(url, headers=ApiConfig.headers(token), json=payload, timeout=self.timeout)
        except requests.RequestException as exc:
            raise MenuApiError(f"PUT {url} failed: {exc}") from exc

        if not response.ok:
            raise MenuApiError(f"PUT {url} returned {response.status_code}", response.status_code, response.text[:2000])

        return response
