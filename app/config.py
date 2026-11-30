from __future__ import annotations

import os


class ApiConfig:
    BASE_URL = "https://internal-api.grubtech.io/gc-bff/menus"

    @classmethod
    def get_url(cls, partner_id: str, menu_id: str) -> str:
        return f"{cls.BASE_URL}/edit/{partner_id}/{menu_id}"

    @classmethod
    def put_url(cls) -> str:
        return cls.BASE_URL

    @staticmethod
    def headers(token: str) -> dict:
        return {
            "accept": "application/json, text/plain, */*",
            "accept-encoding": "gzip, deflate, br, zstd",
            "accept-language": "en-US,en;q=0.8",
            "authorization": f"Bearer {token}",
            "content-type": "application/json",
        }


class AuthConfig:
    MENU_ADMIN_URL = "https://admin-grubcenter.grubtech.io/menu-management/menus/"
    DEBUG_PORT = 9222
    PROFILE_CHOICES = ["Default", "Profile 1", "Profile 2", "Profile 3", "Profile 4", "Profile 5"]
    AUTOMATION_ROOT = os.path.join(
        os.environ.get("LOCALAPPDATA", os.path.expanduser("~")),
        "GrubTokenFetcher",
        "Profiles",
    )
    POLL_INTERVAL_SECONDS = 2.0
    POLL_TIMEOUT_SECONDS = 15 * 60


class SheetConfig:
    META_HEADER = ["Menu Name", "Menu ID", "Currency"]

    COLUMNS = [
        "Category Name", "Category ID",
        "Menu Item Name", "Menu Item ID", "Menu Item External ID",
        "Menu Item Description", "Menu Item Price",
        "Modifier Group Name", "Modifier Group ID",
        "Modifier Name", "Modifier ID", "Modifier External ID", "Modifier Price",
        "Sub-Modifier Group Name", "Sub-Modifier Group ID",
        "Sub-Modifier Name", "Sub-Modifier ID", "Sub-Modifier External ID", "Sub-Modifier Price",
    ]

    DATA_START_ROW = 4

    EDITABLE_PRICE_COLUMNS = {"Menu Item Price", "Modifier Price", "Sub-Modifier Price"}


class MoneyConfig:
    PRECISION = 2

    @classmethod
    def to_major(cls, minor_value: int) -> float:
        return round(minor_value / (10 ** cls.PRECISION), cls.PRECISION)

    @classmethod
    def to_minor(cls, major_value: float) -> int:
        return round(major_value * (10 ** cls.PRECISION))
