from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PriceRow:
    category_name: str
    category_id: str
    item_name: str
    item_id: str
    item_external_id: str | None
    item_description: str
    item_price_major: float

    modifier_group_name: str | None = None
    modifier_group_id: str | None = None
    modifier_name: str | None = None
    modifier_id: str | None = None
    modifier_external_id: str | None = None
    modifier_price_major: float | None = None

    sub_modifier_group_name: str | None = None
    sub_modifier_group_id: str | None = None
    sub_modifier_name: str | None = None
    sub_modifier_id: str | None = None
    sub_modifier_external_id: str | None = None
    sub_modifier_price_major: float | None = None

    def as_row(self) -> list:
        return [
            self.category_name, self.category_id,
            self.item_name, self.item_id, self.item_external_id,
            self.item_description, self.item_price_major,
            self.modifier_group_name, self.modifier_group_id,
            self.modifier_name, self.modifier_id, self.modifier_external_id, self.modifier_price_major,
            self.sub_modifier_group_name, self.sub_modifier_group_id,
            self.sub_modifier_name, self.sub_modifier_id, self.sub_modifier_external_id,
            self.sub_modifier_price_major,
        ]


@dataclass
class PriceChange:
    entity_type: str
    entity_id: str
    name: str
    old_minor: int
    new_minor: int
    applied: bool
    reason: str | None = None
    match_method: str = "id"
    match_count: int = 1
    price_scope: str = "global"
    pushed: bool | None = None
    conflict_note: str | None = None
    source_rows: tuple[int, ...] = ()


@dataclass
class PushOptions:
    update_items: bool = True
    update_modifiers: bool = True
    update_sub_modifiers: bool = True

    validate_by_id: bool = True
    validate_by_name: bool = True
    require_both_id_and_name: bool = False

    # Hierarchy approach: validate each entity against its full root->category
    # chain (sub-modifier: category -> item -> modifier group -> modifier ->
    # sub-modifier group; modifier: category -> item -> modifier group; item:
    # category). Only meaningful with Local price scope so the same id at
    # different positions can carry different prices.
    use_hierarchy: bool = False

    # Default price scope changed to local per request
    item_price_scope: str = "local"
    modifier_price_scope: str = "local"
    sub_modifier_price_scope: str = "local"

    reconcile_items: bool = False
    reconcile_modifiers: bool = False
    reconcile_sub_modifiers: bool = False


@dataclass
class UpdateResult:
    changes: list[PriceChange] = field(default_factory=list)

    @property
    def applied_count(self) -> int:
        return sum(1 for change in self.changes if change.applied)

    @property
    def skipped_count(self) -> int:
        return sum(1 for change in self.changes if not change.applied)
