from __future__ import annotations

import sys
from pathlib import Path


class AssetLoader:
    _ASSET_DIR_NAME = "assets"

    @classmethod
    def path_for(cls, filename: str) -> str:
        for candidate in cls._candidate_paths(filename):
            if candidate.exists():
                return str(candidate)
        return str(cls._package_asset_dir() / filename)

    @classmethod
    def _candidate_paths(cls, filename: str) -> list[Path]:
        candidates: list[Path] = []

        if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
            bundled_root = Path(sys._MEIPASS)
            candidates.extend([
                bundled_root / "app" / cls._ASSET_DIR_NAME / filename,
                bundled_root / cls._ASSET_DIR_NAME / filename,
                bundled_root / filename,
            ])

        candidates.append(cls._package_asset_dir() / filename)
        return candidates

    @classmethod
    def _package_asset_dir(cls) -> Path:
        return Path(__file__).resolve().parent.parent / cls._ASSET_DIR_NAME
