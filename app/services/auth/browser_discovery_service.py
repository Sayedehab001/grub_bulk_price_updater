from __future__ import annotations

import os
from dataclasses import dataclass

from app.config import AuthConfig


@dataclass(frozen=True)
class BrowserInfo:
    name: str
    exe_path: str


class BrowserDiscoveryService:
    _CANDIDATES = {
        "Brave": [
            ("ProgramFiles", "BraveSoftware/Brave-Browser/Application/brave.exe"),
            ("ProgramFiles(x86)", "BraveSoftware/Brave-Browser/Application/brave.exe"),
            ("LOCALAPPDATA", "BraveSoftware/Brave-Browser/Application/brave.exe"),
        ],
        "Chrome": [
            ("ProgramFiles", "Google/Chrome/Application/chrome.exe"),
            ("ProgramFiles(x86)", "Google/Chrome/Application/chrome.exe"),
            ("LOCALAPPDATA", "Google/Chrome/Application/chrome.exe"),
        ],
        "Edge": [
            ("ProgramFiles", "Microsoft/Edge/Application/msedge.exe"),
            ("ProgramFiles(x86)", "Microsoft/Edge/Application/msedge.exe"),
        ],
    }

    def discover(self) -> dict[str, BrowserInfo]:
        found: dict[str, BrowserInfo] = {}
        for name, candidates in self._CANDIDATES.items():
            for env_var, relative_path in candidates:
                root = os.environ.get(env_var, r"C:\Program Files" if env_var == "ProgramFiles" else "")
                exe_path = os.path.join(root, *relative_path.split("/")) if root else None
                if exe_path and os.path.isfile(exe_path):
                    found[name] = BrowserInfo(name=name, exe_path=exe_path)
                    break
        return found

    @staticmethod
    def automation_profile_dir(browser_name: str, profile_label: str) -> str:
        safe_label = "".join(char if char.isalnum() or char in (" ", "-", "_") else "_" for char in profile_label)
        path = os.path.join(AuthConfig.AUTOMATION_ROOT, browser_name, safe_label)
        os.makedirs(path, exist_ok=True)
        return path
