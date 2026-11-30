from __future__ import annotations

import json
import urllib.parse
from typing import Optional

import requests

try:
    import websocket
except ImportError:
    websocket = None

from app.config import AuthConfig


class CdpClient:
    def __init__(self, port: int = AuthConfig.DEBUG_PORT):
        self.port = port

    def is_alive(self) -> bool:
        try:
            response = requests.get(f"http://127.0.0.1:{self.port}/json/version", timeout=1.5)
            return response.status_code == 200
        except requests.RequestException:
            return False

    def find_or_open_tab(self, url: str) -> Optional[dict]:
        try:
            tabs = requests.get(f"http://127.0.0.1:{self.port}/json", timeout=3).json()
        except requests.RequestException:
            tabs = []

        for tab in tabs:
            if tab.get("type") == "page" and tab.get("url", "").startswith(url):
                return tab

        quoted_url = urllib.parse.quote(url, safe="")
        for method in (requests.put, requests.get):
            try:
                response = method(f"http://127.0.0.1:{self.port}/json/new?{quoted_url}", timeout=5)
                if response.status_code == 200:
                    return response.json()
            except requests.RequestException:
                continue
        return None

    def evaluate(self, websocket_url: str, expression: str, timeout: float = 10) -> Optional[str]:
        if websocket is None:
            raise RuntimeError("The 'websocket-client' package is not installed.")

        connection = websocket.create_connection(websocket_url, timeout=timeout)
        try:
            connection.send(json.dumps({
                "id": 1,
                "method": "Runtime.evaluate",
                "params": {"expression": expression, "returnByValue": True},
            }))
            raw_response = connection.recv()
        finally:
            connection.close()

        payload = json.loads(raw_response)
        return payload.get("result", {}).get("result", {}).get("value")
