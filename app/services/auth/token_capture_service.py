from __future__ import annotations

import json
import subprocess
import time
from dataclasses import dataclass
from typing import Callable, Optional

try:
    import websocket
except ImportError:
    websocket = None

from app.config import AuthConfig
from app.services.auth.browser_discovery_service import BrowserDiscoveryService, BrowserInfo
from app.services.auth.cdp_client import CdpClient


@dataclass(frozen=True)
class TokenResult:
    token: str
    source_key: str


class TokenCaptureService:
    def __init__(self, cdp_client: Optional[CdpClient] = None):
        self.cdp_client = cdp_client or CdpClient()
        self._stop_requested = False

    def stop(self) -> None:
        self._stop_requested = True

    def ensure_browser(self, browser: BrowserInfo, profile_label: str, menu_url: str,
                        on_status: Callable[[str], None]) -> bool:
        if self.cdp_client.is_alive():
            on_status("Reusing already-open automation browser window...")
            return True

        on_status(f"Launching a dedicated {browser.name} window for this app...")
        profile_dir = BrowserDiscoveryService.automation_profile_dir(browser.name, profile_label)
        launch_args = [
            browser.exe_path,
            f"--remote-debugging-port={self.cdp_client.port}",
            "--remote-allow-origins=*",
            f"--user-data-dir={profile_dir}",
            "--no-first-run",
            "--no-default-browser-check",
            menu_url,
        ]
        subprocess.Popen(launch_args)

        deadline = time.time() + 30
        while time.time() < deadline:
            if self.cdp_client.is_alive():
                return True
            time.sleep(0.5)
        return False

    @staticmethod
    def _lookup_expression(email: str, partner_id: str) -> str:
        js_email = json.dumps(email)
        js_suffix = json.dumps(f"{partner_id}_{email}.idToken")
        return f"""
        (function() {{
            var email = {js_email};
            var suffix = {js_suffix};
            var fallback = null;
            for (var i = 0; i < localStorage.length; i++) {{
                var key = localStorage.key(i);
                if (!key) continue;
                if (key.endsWith(suffix)) {{
                    return JSON.stringify({{ key: key, value: localStorage.getItem(key) }});
                }}
                if (!fallback && key.endsWith('.idToken') && key.indexOf(email) !== -1) {{
                    fallback = JSON.stringify({{ key: key, value: localStorage.getItem(key) }});
                }}
            }}
            return fallback;
        }})()
        """

    def capture(self, browser: BrowserInfo, profile_label: str, email: str, partner_id: str,
                menu_url: str, on_status: Callable[[str], None]) -> TokenResult:
        self._stop_requested = False

        if websocket is None:
            raise RuntimeError("The 'websocket-client' package is not installed.\nRun: pip install websocket-client")

        if not self.ensure_browser(browser, profile_label, menu_url, on_status):
            raise RuntimeError("Browser did not become ready for remote debugging in time.")

        target_tab = self.cdp_client.find_or_open_tab(menu_url)
        if target_tab is None:
            raise RuntimeError("Could not find or open the menu page in the automation browser.")

        expression = self._lookup_expression(email, partner_id)
        deadline = time.time() + AuthConfig.POLL_TIMEOUT_SECONDS
        on_status("Waiting for you to log in (checking automatically)...")

        attempt = 0
        while time.time() < deadline and not self._stop_requested:
            attempt += 1
            websocket_url = target_tab.get("webSocketDebuggerUrl")
            if websocket_url:
                try:
                    result_value = self.cdp_client.evaluate(websocket_url, expression)
                    if result_value:
                        parsed = json.loads(result_value)
                        return TokenResult(token=parsed.get("value", ""), source_key=parsed.get("key", ""))
                except Exception:
                    target_tab = self.cdp_client.find_or_open_tab(menu_url) or target_tab

            if attempt % 5 == 0:
                on_status("Still waiting for login / token to appear...")
            time.sleep(AuthConfig.POLL_INTERVAL_SECONDS)

        if self._stop_requested:
            raise InterruptedError("Stopped.")
        raise TimeoutError("Timed out waiting for the token. Make sure you finished logging in, then try again.")
