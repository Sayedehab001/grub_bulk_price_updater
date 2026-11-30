from __future__ import annotations

from typing import Optional


class ParsedPrice:
    def __init__(self, value: Optional[float], is_valid: bool):
        self.value = value
        self.is_valid = is_valid


class PriceParser:
    @staticmethod
    def parse(raw_value) -> ParsedPrice:
        if raw_value is None:
            return ParsedPrice(None, True)
        if isinstance(raw_value, (int, float)):
            return ParsedPrice(float(raw_value), True)

        text = str(raw_value).strip()
        if text == "":
            return ParsedPrice(None, True)

        cleaned = "".join(char for char in text if char.isdigit() or char in ".-")
        try:
            return ParsedPrice(float(cleaned), True)
        except ValueError:
            return ParsedPrice(None, False)

    @staticmethod
    def blank_to_none(raw_value) -> Optional[str]:
        if raw_value is None or str(raw_value).strip() == "":
            return None
        return str(raw_value)
