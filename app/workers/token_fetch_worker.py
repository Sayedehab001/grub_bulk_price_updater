from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from app.services.auth.browser_discovery_service import BrowserInfo
from app.services.auth.token_capture_service import TokenCaptureService, TokenResult


class TokenFetchWorker(QObject):
    status = Signal(str)
    finished = Signal(bool, object, str)

    def __init__(self, browser: BrowserInfo, profile_label: str, email: str, partner_id: str, menu_url: str):
        super().__init__()
        self._browser = browser
        self._profile_label = profile_label
        self._email = email
        self._partner_id = partner_id
        self._menu_url = menu_url
        self._capture_service = TokenCaptureService()

    def stop(self) -> None:
        self._capture_service.stop()

    def run(self) -> None:
        try:
            result: TokenResult = self._capture_service.capture(
                self._browser, self._profile_label, self._email, self._partner_id,
                self._menu_url, on_status=self.status.emit,
            )
            self.finished.emit(True, result, "")
        except InterruptedError:
            self.finished.emit(False, None, "Stopped.")
        except Exception as exc:
            self.finished.emit(False, None, str(exc))
