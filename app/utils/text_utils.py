from __future__ import annotations


class TextExtractor:
    @staticmethod
    def plain_text(value) -> str:
        if value is None:
            return ""
        if isinstance(value, dict):
            return value.get("text", "") or ""
        return str(value)

    @classmethod
    def normalized(cls, value) -> str:
        return " ".join(cls.plain_text(value).strip().split()).casefold()
