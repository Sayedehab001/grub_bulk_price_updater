from __future__ import annotations

from app.config import MoneyConfig
from app.models.menu_models import MenuSummary
from app.models.price_models import PriceRow
from app.utils.text_utils import TextExtractor


class MenuFlattenerService:
    @staticmethod
    def summarize(payload: dict) -> MenuSummary:
        menu = payload.get("menu", {})
        categories = menu.get("categories", [])
        item_count = 0
        modifier_count = 0
        currency_code = ""

        for category in categories:
            items = category.get("items", [])
            item_count += len(items)
            for item in items:
                price = item.get("price") or {}
                currency_code = currency_code or price.get("currencyCode", "")
                for modifier_group in item.get("modifierGroups", []):
                    modifier_count += len(modifier_group.get("modifiers", []))

        return MenuSummary(
            menu_id=menu.get("id", payload.get("id", "")),
            menu_name=TextExtractor.plain_text(menu.get("name")),
            currency_code=currency_code,
            category_count=len(categories),
            item_count=item_count,
            modifier_count=modifier_count,
        )

    @classmethod
    def flatten(cls, payload: dict) -> list[PriceRow]:
        rows: list[PriceRow] = []
        menu = payload.get("menu", {})

        for category in menu.get("categories", []):
            category_context = cls._CategoryContext(category)
            for item in category.get("items", []):
                cls._flatten_item(rows, category_context, item)

        return rows

    class _CategoryContext:
        def __init__(self, category: dict):
            self.name = TextExtractor.plain_text(category.get("name"))
            self.id = category.get("id", "")

    @classmethod
    def _flatten_item(cls, rows: list[PriceRow], category_context: "_CategoryContext", item: dict) -> None:
        item_name = item.get("name", "")
        item_id = item.get("id", "")
        item_external_id = item.get("externalId")
        item_description = TextExtractor.plain_text(item.get("description"))
        item_price_major = MoneyConfig.to_major((item.get("price") or {}).get("value", 0))

        base_row_kwargs = dict(
            category_name=category_context.name, category_id=category_context.id,
            item_name=item_name, item_id=item_id, item_external_id=item_external_id,
            item_description=item_description, item_price_major=item_price_major,
        )

        modifier_groups = item.get("modifierGroups", [])
        if not modifier_groups:
            rows.append(PriceRow(**base_row_kwargs))
            return

        for modifier_group in modifier_groups:
            cls._flatten_modifier_group(rows, base_row_kwargs, modifier_group)

    @classmethod
    def _flatten_modifier_group(cls, rows: list[PriceRow], base_row_kwargs: dict, modifier_group: dict) -> None:
        group_name = modifier_group.get("name", "")
        group_id = modifier_group.get("modifierGroupId", "")
        modifiers = modifier_group.get("modifiers", [])

        row_kwargs = {**base_row_kwargs, "modifier_group_name": group_name, "modifier_group_id": group_id}
        if not modifiers:
            rows.append(PriceRow(**row_kwargs))
            return

        for modifier in modifiers:
            cls._flatten_modifier(rows, row_kwargs, modifier)

    @classmethod
    def _flatten_modifier(cls, rows: list[PriceRow], row_kwargs: dict, modifier: dict) -> None:
        modifier_name = modifier.get("name", "")
        modifier_id = modifier.get("modifierId", "")
        modifier_external_id = modifier.get("externalId")
        modifier_price_major = MoneyConfig.to_major((modifier.get("price") or {}).get("value", 0))

        row_kwargs = {
            **row_kwargs,
            "modifier_name": modifier_name, "modifier_id": modifier_id,
            "modifier_external_id": modifier_external_id, "modifier_price_major": modifier_price_major,
        }

        sub_groups = modifier.get("modifierGroupTemplates", [])
        if not sub_groups:
            rows.append(PriceRow(**row_kwargs))
            return

        for sub_group in sub_groups:
            cls._flatten_sub_group(rows, row_kwargs, sub_group)

    @classmethod
    def _flatten_sub_group(cls, rows: list[PriceRow], row_kwargs: dict, sub_group: dict) -> None:
        sub_group_name = sub_group.get("name", "")


        sub_group_id = sub_group.get("id") or sub_group.get("templateId", "")
        sub_modifiers = sub_group.get("modifiers", [])
        modifier_pointers = sub_group.get("modifierPointers", [])

        row_kwargs = {
            **row_kwargs,
            "sub_modifier_group_name": sub_group_name, "sub_modifier_group_id": sub_group_id,
        }

        if not sub_modifiers and not modifier_pointers:
            rows.append(PriceRow(**row_kwargs))
            return

        for sub_modifier in sub_modifiers:
            rows.append(PriceRow(
                **row_kwargs,
                sub_modifier_name=sub_modifier.get("name", ""),


                sub_modifier_id=sub_modifier.get("id") or sub_modifier.get("modifierId", ""),
                sub_modifier_external_id=sub_modifier.get("externalId"),
                sub_modifier_price_major=MoneyConfig.to_major((sub_modifier.get("price") or {}).get("value", 0)),
            ))

        for pointer in modifier_pointers:
            rows.append(PriceRow(
                **row_kwargs,
                sub_modifier_name=TextExtractor.plain_text(pointer.get("name")),
                sub_modifier_id=pointer.get("id") or pointer.get("modifierId", ""),
                sub_modifier_external_id=pointer.get("externalId"),
                sub_modifier_price_major=MoneyConfig.to_major((pointer.get("price") or {}).get("value", 0)),
            ))
