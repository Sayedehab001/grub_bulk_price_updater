from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from app.services.menu_api_service import MenuApiError, MenuApiService


class PayloadFetchWorker(QObject):
    finished = Signal(bool, object, str)

    def __init__(self, partner_id: str, menu_id: str, token: str):
        super().__init__()
        self._partner_id = partner_id
        self._menu_id = menu_id
        self._token = token
        self._api = MenuApiService()

    def run(self) -> None:
        try:
            payload = self._api.fetch_menu(self._partner_id, self._menu_id, self._token)
            self.finished.emit(True, payload, "")
        except MenuApiError as exc:
            self.finished.emit(False, None, str(exc))
        except Exception as exc:
            self.finished.emit(False, None, f"Unexpected error: {exc}")
