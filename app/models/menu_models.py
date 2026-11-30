from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class MenuSummary:
    menu_id: str
    menu_name: str
    currency_code: str
    category_count: int = 0
    item_count: int = 0
    modifier_count: int = 0


@dataclass
class MenuDiagnostics:
    live_item_count: int = 0
    live_modifier_count: int = 0
    live_sub_modifier_count: int = 0
    live_item_ids_sample: list[str] = field(default_factory=list)
    sheet_item_ids_sample: list[str] = field(default_factory=list)
    id_overlap_count: int = 0
    duplicate_live_item_ids: dict[str, int] = field(default_factory=dict)
    top_level_keys: list[str] = field(default_factory=list)

    @property
    def looks_structurally_broken(self) -> bool:
        return self.live_item_count == 0
