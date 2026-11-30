from __future__ import annotations

from typing import Callable, Optional

from app.config import MoneyConfig
from app.models.menu_models import MenuDiagnostics
from app.models.price_models import PriceChange, PushOptions, UpdateResult
from app.services.excel.excel_import_service import SheetRow
from app.utils.text_utils import TextExtractor


# ---------------------------------------------------------------------------
# Row-side scope helpers
#
# Every level of the hierarchy (category -> item -> modifier group ->
# modifier -> sub-modifier group -> sub-modifier) can be identified in the
# sheet by an id, a name, or both. A "scope" value is whichever of those the
# row actually has, normalized so it can be used as a dict key.
# ---------------------------------------------------------------------------

def _category_scope(category: dict) -> str:
    return category.get("id") or TextExtractor.normalized(TextExtractor.plain_text(category.get("name")))


def _row_category_scope(row: SheetRow) -> str:
    return row.category_id or TextExtractor.normalized(row.category_name or "")


def _row_item_scope(row: SheetRow) -> str:
    return row.item_id or TextExtractor.normalized(row.item_name or "")


def _row_modifier_group_scope(row: SheetRow) -> str:
    return row.modifier_group_id or TextExtractor.normalized(row.modifier_group_name or "")


def _row_modifier_scope(row: SheetRow) -> str:
    return row.modifier_id or TextExtractor.normalized(row.modifier_name or "")


def _row_sub_modifier_group_scope(row: SheetRow) -> str:
    return row.sub_modifier_group_id or TextExtractor.normalized(row.sub_modifier_group_name or "")


def _validate_with_hierarchy(options: PushOptions, entity_type: str) -> bool:
    """Whether lookups must walk the full root->category chain for this entity type.

    The hierarchy approach forces Local-style validation for every entity type.
    Otherwise a Global price scope means menu-wide lookups and Local means the
    entity's own category/item/... chain.
    """
    if options.use_hierarchy:
        return True
    scopes = {
        "item": options.item_price_scope,
        "modifier": options.modifier_price_scope,
        "sub_modifier": options.sub_modifier_price_scope,
    }
    return scopes.get(entity_type, "local") == "local"


class MenuEntityIndexes:
    """
    Indexes every entity in the live menu under two kinds of keys:

    - a flat, menu-wide key (Global scope) -- id or name alone.
    - a full-hierarchy key (Local scope) -- id or name *plus* every ancestor
      above it: category -> item -> modifier group -> modifier -> sub-modifier
      group. This is what makes Local scope a true hierarchy walk rather than
      "match against the immediate parent only": a sub-modifier only resolves
      to a live entity whose whole ancestor chain, back up to category, agrees
      with what the sheet says.

    An item can legitimately be referenced from the sheet by more than one
    identifier -- its own id, or a shared recipeId that several items (e.g.
    the same dish listed in two categories) can carry. Every modifier and
    sub-modifier under that item is registered under *all* of the item's
    identifiers, so Local matching still finds the right one no matter which
    identifier ended up in the "Menu Item ID" column, while never bleeding
    into a different item that merely shares that recipeId.
    """

    def __init__(self, payload: dict):
        self.item_by_id_global: dict[str, list[dict]] = {}
        self.item_by_lookup_id_global: dict[str, list[dict]] = {}
        self.item_by_name_global: dict[str, list[dict]] = {}
        self.item_by_lookup_id_local: dict[tuple[str, str], list[dict]] = {}
        self.item_by_name_local: dict[tuple[str, str], list[dict]] = {}

        self.modifier_by_id_global: dict[str, list[dict]] = {}
        self.modifier_by_name_global: dict[str, list[dict]] = {}
        self.modifier_by_id_local: dict[tuple, list[dict]] = {}
        self.modifier_by_name_local: dict[tuple, list[dict]] = {}

        self.sub_modifier_by_id_global: dict[str, list[dict]] = {}
        self.sub_modifier_by_name_global: dict[str, list[dict]] = {}
        self.sub_modifier_by_id_local: dict[tuple, list[dict]] = {}
        self.sub_modifier_by_name_local: dict[tuple, list[dict]] = {}

        self._build(payload)

    def _build(self, payload: dict) -> None:
        for category in payload.get("menu", {}).get("categories", []):
            scope = _category_scope(category)
            for item in category.get("items", []):
                self._index_item(item, scope)

    def _index_item(self, item: dict, category_scope: str) -> None:
        item_id = item.get("id", "")
        item_recipe_id = item.get("recipeId", "")
        item_name = TextExtractor.plain_text(item.get("name"))
        item_name_norm = TextExtractor.normalized(item_name)

        if item_id:
            self.item_by_id_global.setdefault(item_id, []).append(item)
            self.item_by_lookup_id_global.setdefault(item_id, []).append(item)
            self.item_by_lookup_id_local.setdefault((category_scope, item_id), []).append(item)
        if item_recipe_id:
            self.item_by_lookup_id_global.setdefault(item_recipe_id, []).append(item)
            self.item_by_lookup_id_local.setdefault((category_scope, item_recipe_id), []).append(item)
        if item_name_norm:
            self.item_by_name_global.setdefault(item_name_norm, []).append(item)
            self.item_by_name_local.setdefault((category_scope, item_name_norm), []).append(item)

        # Every identifier the sheet could plausibly use for *this* item instance.
        item_scope_keys = {key for key in (item_id, item_recipe_id, item_name_norm) if key} or {""}

        for modifier_group in item.get("modifierGroups", []):
            group_id = modifier_group.get("modifierGroupId", "")
            group_name_norm = TextExtractor.normalized(TextExtractor.plain_text(modifier_group.get("name")))
            group_scope_keys = {key for key in (group_id, group_name_norm) if key} or {""}

            for modifier in modifier_group.get("modifiers", []):
                self._index_modifier(modifier, category_scope, item_scope_keys, group_scope_keys)

    def _index_modifier(self, modifier: dict, category_scope: str,
                         item_scope_keys: set[str], group_scope_keys: set[str]) -> None:
        modifier_id = modifier.get("modifierId", "")
        modifier_name = TextExtractor.plain_text(modifier.get("name"))
        modifier_name_norm = TextExtractor.normalized(modifier_name)

        if modifier_id:
            self.modifier_by_id_global.setdefault(modifier_id, []).append(modifier)
        if modifier_name_norm:
            self.modifier_by_name_global.setdefault(modifier_name_norm, []).append(modifier)

        for item_key in item_scope_keys:
            for group_key in group_scope_keys:
                local_prefix = (category_scope, item_key, group_key)
                if modifier_id:
                    self.modifier_by_id_local.setdefault(local_prefix + (modifier_id,), []).append(modifier)
                if modifier_name_norm:
                    self.modifier_by_name_local.setdefault(local_prefix + (modifier_name_norm,), []).append(modifier)

        modifier_scope_keys = {key for key in (modifier_id, modifier_name_norm) if key} or {""}

        for sub_group in modifier.get("modifierGroupTemplates", []):
            sub_group_id = sub_group.get("id") or sub_group.get("templateId", "")
            sub_group_name_norm = TextExtractor.normalized(TextExtractor.plain_text(sub_group.get("name")))
            sub_group_scope_keys = {key for key in (sub_group_id, sub_group_name_norm) if key} or {""}

            for sub_modifier in sub_group.get("modifiers", []):
                self._index_sub_entity(
                    sub_modifier, category_scope, item_scope_keys, group_scope_keys,
                    modifier_scope_keys, sub_group_scope_keys,
                )
            for pointer in sub_group.get("modifierPointers", []):
                self._index_sub_entity(
                    pointer, category_scope, item_scope_keys, group_scope_keys,
                    modifier_scope_keys, sub_group_scope_keys,
                )

    def _index_sub_entity(self, entity: dict, category_scope: str, item_scope_keys: set[str],
                           group_scope_keys: set[str], modifier_scope_keys: set[str],
                           sub_group_scope_keys: set[str]) -> None:
        primary_id = entity.get("id") or entity.get("modifierId", "")
        sub_name = TextExtractor.plain_text(entity.get("name"))
        sub_name_norm = TextExtractor.normalized(sub_name)

        if primary_id:
            self.sub_modifier_by_id_global.setdefault(primary_id, []).append(entity)
        if sub_name_norm:
            self.sub_modifier_by_name_global.setdefault(sub_name_norm, []).append(entity)

        for item_key in item_scope_keys:
            for group_key in group_scope_keys:
                for modifier_key in modifier_scope_keys:
                    for sub_group_key in sub_group_scope_keys:
                        local_prefix = (category_scope, item_key, group_key, modifier_key, sub_group_key)
                        if primary_id:
                            self.sub_modifier_by_id_local.setdefault(
                                local_prefix + (primary_id,), []
                            ).append(entity)
                        if sub_name_norm:
                            self.sub_modifier_by_name_local.setdefault(
                                local_prefix + (sub_name_norm,), []
                            ).append(entity)


class SheetPriceSyncService:
    """
    Reconciles sheet rows that disagree on price *within the same scope*.
    This never runs unless the corresponding "reconcile" option is on, and
    it always groups by the same full hierarchy chain the actual push will
    use, so a Local reconcile never merges two rows that Local matching
    would treat as different targets.
    """

    def apply(self, sheet_rows: list[SheetRow], options: PushOptions) -> tuple[list[SheetRow], list[str]]:
        rows = list(sheet_rows)
        logs: list[str] = []

        if options.reconcile_items:
            rows, item_logs = self._sync_entity(rows, "item", options)
            logs.extend(item_logs)
        if options.reconcile_modifiers:
            rows, modifier_logs = self._sync_entity(rows, "modifier", options)
            logs.extend(modifier_logs)
        if options.reconcile_sub_modifiers:
            rows, sub_modifier_logs = self._sync_entity(rows, "sub_modifier", options)
            logs.extend(sub_modifier_logs)

        return rows, logs

    def _sync_entity(self, sheet_rows: list[SheetRow], entity_type: str, options: PushOptions
                      ) -> tuple[list[SheetRow], list[str]]:
        logs: list[str] = []
        seen: dict[tuple, float | None] = {}
        touched = 0
        groups_seen: set[tuple] = set()
        scope_label = self._scope_for(entity_type, options)

        for row in sheet_rows:
            descriptor = self._describe_row(row, entity_type, options)
            if descriptor is None:
                continue

            match_key = _match_key(descriptor.group_id, descriptor.entity_name, options)
            if match_key is None:
                continue

            effective_key = (descriptor.scope, match_key)
            groups_seen.add(effective_key)
            if effective_key not in seen:
                seen[effective_key] = descriptor.price_value
                continue

            first_price = seen[effective_key]
            if first_price is None and descriptor.price_value is not None:
                seen[effective_key] = descriptor.price_value
                continue

            if descriptor.price_value is not None and first_price is not None and descriptor.price_value != first_price:
                touched += 1
                logs.append(
                    f"{entity_type.replace('_', ' ').title()} reconcile ({scope_label}): row {row.row_number} "
                    f"overwrote {descriptor.row_description} price from {descriptor.price_value:.2f} to {first_price:.2f}."
                )
                self._apply_synced_price(row, entity_type, first_price)

        logs.append(
            f"{entity_type.replace('_', ' ').title()} reconcile ({scope_label}): scanned {len(groups_seen)} group(s), "
            f"reconciled {touched} conflicting row(s)."
        )
        return sheet_rows, logs

    @staticmethod
    def _scope_for(entity_type: str, options: PushOptions) -> str:
        if entity_type == "item":
            return options.item_price_scope
        if entity_type == "modifier":
            return options.modifier_price_scope
        return options.sub_modifier_price_scope

    class _RowDescriptor:
        def __init__(self, group_id: str, entity_name: str, price_value, row_description: str, scope):
            self.group_id = group_id
            self.entity_name = entity_name
            self.price_value = price_value
            self.row_description = row_description
            self.scope = scope

    def _describe_row(self, row: SheetRow, entity_type: str, options: PushOptions) -> Optional["_RowDescriptor"]:
        if entity_type == "item":
            local = _validate_with_hierarchy(options, "item")
            scope = _row_category_scope(row) if local else None
            return self._RowDescriptor(
                group_id=row.item_id or "", entity_name=row.item_name or "", price_value=row.item_price_major,
                row_description=f"item '{row.item_name or row.item_id or 'unknown'}'",
                scope=scope,
            )
        if entity_type == "modifier":
            local = _validate_with_hierarchy(options, "modifier")
            scope = _modifier_local_scope(row) if local else None
            return self._RowDescriptor(
                group_id=row.modifier_id or "", entity_name=row.modifier_name or "", price_value=row.modifier_price_major,
                row_description=f"modifier '{row.modifier_name or row.modifier_id or 'unknown'}' on item '{row.item_name or row.item_id or 'unknown'}'",
                scope=scope,
            )

        local = _validate_with_hierarchy(options, "sub_modifier")
        scope = _sub_modifier_local_scope(row) if local else None
        return self._RowDescriptor(
            group_id=row.sub_modifier_id or "", entity_name=row.sub_modifier_name or "",
            price_value=row.sub_modifier_price_major,
            row_description=f"sub-modifier '{row.sub_modifier_name or row.sub_modifier_id or 'unknown'}' under modifier '{row.modifier_name or row.modifier_id or 'unknown'}'",
            scope=scope,
        )

    @staticmethod
    def _apply_synced_price(row: SheetRow, entity_type: str, price: float) -> None:
        if entity_type == "item":
            row.item_price_major = price
        elif entity_type == "modifier":
            row.modifier_price_major = price
        else:
            row.sub_modifier_price_major = price


def _modifier_local_scope(row: SheetRow) -> tuple:
    """Full ancestor chain for a modifier row: category -> item -> modifier group."""
    return (_row_category_scope(row), _row_item_scope(row), _row_modifier_group_scope(row))


def _sub_modifier_local_scope(row: SheetRow) -> tuple:
    """Full ancestor chain for a sub-modifier row: category -> item -> modifier group -> modifier -> sub-modifier group."""
    return (
        _row_category_scope(row), _row_item_scope(row), _row_modifier_group_scope(row),
        _row_modifier_scope(row), _row_sub_modifier_group_scope(row),
    )


def _match_key(id_value: Optional[str], name_value: Optional[str], options: PushOptions):
    """The key rows/entities are grouped or matched by."""
    name_key = TextExtractor.normalized(name_value) if name_value else ""

    if options.require_both_id_and_name:
        if id_value and name_key:
            return ("id+name", id_value, name_key)
        return None
    if options.validate_by_id and id_value:
        return ("id", id_value)
    if options.validate_by_name and name_key:
        return ("name", name_key)
    return None


class _TargetGroup:
    """All sheet rows that resolve to the *same* live entity for one entity type."""

    __slots__ = ("id_value", "name_value", "scope_used", "entries")

    def __init__(self, id_value: str, name_value: str, scope_used: str = "global"):
        self.id_value = id_value
        self.name_value = name_value
        self.scope_used = scope_used
        self.entries: list[tuple[SheetRow, float]] = []

    def add(self, row: SheetRow, price_major: float) -> None:
        self.entries.append((row, price_major))

    def resolve(self, sync_enabled: bool = True) -> tuple[int, bool, Optional[str], tuple[int, ...]]:
        source_rows = tuple(row.row_number for row, _ in self.entries)

        if not sync_enabled and self.entries:
            _last_row, last_price = self.entries[-1]
            return MoneyConfig.to_minor(last_price), False, None, source_rows

        minors = [MoneyConfig.to_minor(price) for _, price in self.entries]
        order: list[int] = []
        counts: dict[int, int] = {}
        for minor in minors:
            if minor not in counts:
                order.append(minor)
            counts[minor] = counts.get(minor, 0) + 1

        if len(order) == 1:
            return order[0], False, None, source_rows

        max_count = max(counts.values())
        winners = [minor for minor in order if counts[minor] == max_count]
        winner = winners[0] if len(winners) == 1 else order[0]

        breakdown = ", ".join(f"row {row.row_number}={price:.2f}" for row, price in self.entries)
        tie_note = " (tie -- used first occurrence)" if len(winners) > 1 else ""
        note = (
            f"{len(self.entries)} sheet row(s) map to the same entity but disagree on price: "
            f"{breakdown}. Used {MoneyConfig.to_major(winner):.2f}{tie_note}. "
            f"Enable Reconcile for this scope to resolve duplicates automatically."
        )
        return winner, True, note, source_rows


class PriceUpdateService:
    def __init__(self):
        self._sync_service = SheetPriceSyncService()

    def diagnose(self, payload: dict, sheet_rows: list[SheetRow]) -> MenuDiagnostics:
        indexes = MenuEntityIndexes(payload)

        diagnostics = MenuDiagnostics()
        diagnostics.top_level_keys = list(payload.keys())
        diagnostics.live_item_count = sum(len(entities) for entities in indexes.item_by_id_global.values())
        diagnostics.live_modifier_count = sum(len(entities) for entities in indexes.modifier_by_id_global.values())
        diagnostics.live_sub_modifier_count = sum(len(entities) for entities in indexes.sub_modifier_by_id_global.values())
        diagnostics.live_item_ids_sample = list(indexes.item_by_id_global.keys())[:10]
        diagnostics.duplicate_live_item_ids = {
            item_id: len(entities) for item_id, entities in indexes.item_by_id_global.items() if len(entities) > 1
        }

        sheet_item_ids = [row.item_id for row in sheet_rows if row.item_id]
        diagnostics.sheet_item_ids_sample = sheet_item_ids[:10]
        diagnostics.id_overlap_count = sum(
            1 for item_id in set(sheet_item_ids) if item_id in indexes.item_by_lookup_id_global
        )

        return diagnostics

    def apply(self, payload: dict, sheet_rows: list[SheetRow],
              on_progress: Optional[Callable[[int, int], None]] = None,
              on_change: Optional[Callable[[PriceChange], None]] = None) -> UpdateResult:
        pending_changes = self.compute_changes(payload, sheet_rows)
        result = UpdateResult()
        total = len(pending_changes)

        for done, change in enumerate(pending_changes, start=1):
            self.apply_one(change)
            result.changes.append(change)
            if on_progress:
                on_progress(done, total)
            if on_change:
                on_change(change)

        return result

    def compute_changes(self, payload: dict, sheet_rows: list[SheetRow],
                         options: Optional[PushOptions] = None,
                         sync_report: list[str] | None = None) -> list[PriceChange]:
        if options is None:
            options = PushOptions()

        if options.reconcile_items or options.reconcile_modifiers or options.reconcile_sub_modifiers:
            sheet_rows, logs = self._sync_service.apply(sheet_rows, options)
            if sync_report is not None:
                sync_report.extend(logs)

        indexes = MenuEntityIndexes(payload)

        changes: list[PriceChange] = []
        changes.extend(self._compute_item_changes(sheet_rows, indexes, options))
        changes.extend(self._compute_modifier_changes(sheet_rows, indexes, options))
        changes.extend(self._compute_sub_modifier_changes(sheet_rows, indexes, options))
        return changes

    def _compute_item_changes(self, sheet_rows: list[SheetRow], indexes: MenuEntityIndexes,
                               options: PushOptions) -> list[PriceChange]:
        if not options.update_items:
            return []

        local = _validate_with_hierarchy(options, "item")
        groups: dict[tuple, _TargetGroup] = {}
        for row in sheet_rows:
            if row.item_price_major is None:
                continue
            key = _match_key(row.item_id, row.item_name, options)
            if key is None:
                continue
            scope = _row_category_scope(row) if local else None
            group_key = (scope, key)
            group = groups.setdefault(
                group_key, _TargetGroup(row.item_id or "", row.item_name or "", options.item_price_scope)
            )
            group.add(row, row.item_price_major)

        changes = []
        for (scope, _key), group in groups.items():
            # Match resolution follows the scope: Global resolves menu-wide,
            # Local/hierarchy scopes the lookup to the row's own category chain.
            if local:
                validation_scope = _row_category_scope(group.entries[0][0]) if group.entries else None
            else:
                validation_scope = None
            entities, method = self._resolve_item(group.id_value, group.name_value, validation_scope, indexes, options)
            changes.append(self._build_change("item", group, entities, method, options.reconcile_items))
        return changes

    def _compute_modifier_changes(self, sheet_rows: list[SheetRow], indexes: MenuEntityIndexes,
                                   options: PushOptions) -> list[PriceChange]:
        if not options.update_modifiers:
            return []

        local = _validate_with_hierarchy(options, "modifier")
        groups: dict[tuple, _TargetGroup] = {}
        for row in sheet_rows:
            if row.modifier_price_major is None or not (row.modifier_id or row.modifier_name):
                continue
            key = _match_key(row.modifier_id, row.modifier_name, options)
            if key is None:
                continue
            scope = _modifier_local_scope(row) if local else None
            group_key = (scope, key)
            group = groups.setdefault(
                group_key, _TargetGroup(row.modifier_id or "", row.modifier_name or "", options.modifier_price_scope)
            )
            group.add(row, row.modifier_price_major)

        changes = []
        for (scope, _key), group in groups.items():
            if local:
                validation_scope = _modifier_local_scope(group.entries[0][0]) if group.entries else None
            else:
                validation_scope = None
            entities, method = self._resolve_modifier(group.id_value, group.name_value, validation_scope, indexes, options)
            changes.append(self._build_change("modifier", group, entities, method, options.reconcile_modifiers))
        return changes

    def _compute_sub_modifier_changes(self, sheet_rows: list[SheetRow], indexes: MenuEntityIndexes,
                                       options: PushOptions) -> list[PriceChange]:
        if not options.update_sub_modifiers:
            return []

        local = _validate_with_hierarchy(options, "sub_modifier")
        groups: dict[tuple, _TargetGroup] = {}
        for row in sheet_rows:
            if row.sub_modifier_price_major is None or not (row.sub_modifier_id or row.sub_modifier_name):
                continue
            key = _match_key(row.sub_modifier_id, row.sub_modifier_name, options)
            if key is None:
                continue
            scope = _sub_modifier_local_scope(row) if local else None
            group_key = (scope, key)
            group = groups.setdefault(
                group_key,
                _TargetGroup(row.sub_modifier_id or "", row.sub_modifier_name or "", options.sub_modifier_price_scope),
            )
            group.add(row, row.sub_modifier_price_major)

        changes = []
        for (scope, _key), group in groups.items():
            if local:
                validation_scope = _sub_modifier_local_scope(group.entries[0][0]) if group.entries else None
            else:
                validation_scope = None
            entities, method = self._resolve_sub_modifier(group.id_value, group.name_value, validation_scope, indexes, options)
            changes.append(self._build_change("sub_modifier", group, entities, method, options.reconcile_sub_modifiers))
        return changes

    @staticmethod
    def _resolve_item(item_id: str, item_name: str, category_scope, indexes: MenuEntityIndexes, options: PushOptions):
        local = category_scope is not None
        id_hits = None
        if options.validate_by_id and item_id:
            id_hits = (
                indexes.item_by_lookup_id_local.get((category_scope, item_id))
                if local else indexes.item_by_lookup_id_global.get(item_id)
            )

        name_key = TextExtractor.normalized(item_name) if item_name else ""
        name_hits = None
        if options.validate_by_name and name_key:
            name_hits = (
                indexes.item_by_name_local.get((category_scope, name_key))
                if local else indexes.item_by_name_global.get(name_key)
            )

        if options.require_both_id_and_name:
            return (
                _intersect_by_name(id_hits, name_key, allow_nameless=options.use_hierarchy),
                "id+name" if id_hits and name_key else "none",
            )

        if id_hits:
            return id_hits, "id" + (" (hierarchy)" if options.use_hierarchy and local else "")
        if name_hits:
            suffix = " (hierarchy)" if options.use_hierarchy and local else " (scoped to category)"
            return name_hits, "name" + suffix
        return [], "none"

    @staticmethod
    def _resolve_modifier(modifier_id: str, modifier_name: str, scope, indexes: MenuEntityIndexes, options: PushOptions):
        """
        `scope`, when Local, is the full (category, item, modifier group) chain
        built from the sheet row -- a modifier only resolves if it lives under
        that exact category -> item -> modifier group path in the live menu.
        """
        local = scope is not None
        id_hits = None
        if options.validate_by_id and modifier_id:
            id_hits = (
                indexes.modifier_by_id_local.get(scope + (modifier_id,))
                if local else indexes.modifier_by_id_global.get(modifier_id)
            )

        name_key = TextExtractor.normalized(modifier_name) if modifier_name else ""
        name_hits = None
        if options.validate_by_name and name_key:
            name_hits = (
                indexes.modifier_by_name_local.get(scope + (name_key,))
                if local else indexes.modifier_by_name_global.get(name_key)
            )

        if options.require_both_id_and_name:
            return (
                _intersect_by_name(id_hits, name_key, allow_nameless=options.use_hierarchy),
                "id+name" if id_hits and name_key else "none",
            )

        if id_hits:
            return id_hits, "id" + (" (hierarchy)" if options.use_hierarchy and local else "")
        if name_hits:
            suffix = " (hierarchy)" if options.use_hierarchy and local else " (scoped to category/item/group)"
            return name_hits, "name" + suffix
        return [], "none"

    @staticmethod
    def _resolve_sub_modifier(sub_modifier_id: str, sub_modifier_name: str, scope, indexes: MenuEntityIndexes, options: PushOptions):
        """
        `scope`, when Local, is the full (category, item, modifier group,
        modifier, sub-modifier group) chain built from the sheet row -- the
        walk the sheet drives from the leaf back up to the category.
        """
        local = scope is not None
        id_hits = None
        if options.validate_by_id and sub_modifier_id:
            id_hits = (
                indexes.sub_modifier_by_id_local.get(scope + (sub_modifier_id,))
                if local else indexes.sub_modifier_by_id_global.get(sub_modifier_id)
            )

        name_key = TextExtractor.normalized(sub_modifier_name) if sub_modifier_name else ""
        name_hits = None
        if options.validate_by_name and name_key:
            name_hits = (
                indexes.sub_modifier_by_name_local.get(scope + (name_key,))
                if local else indexes.sub_modifier_by_name_global.get(name_key)
            )

        if options.require_both_id_and_name:
            return (
                _intersect_by_name(id_hits, name_key, allow_nameless=options.use_hierarchy),
                "id+name" if id_hits and name_key else "none",
            )

        if id_hits:
            return id_hits, "id" + (" (hierarchy)" if options.use_hierarchy and local else "")
        if name_hits:
            suffix = " (hierarchy)" if options.use_hierarchy and local else " (scoped to category/item/group/modifier)"
            return name_hits, "name" + suffix
        return [], "none"

    def apply_one(self, change: PriceChange) -> None:
        for entity in getattr(change, "_entities", []):
            price = entity.get("price") or {}
            price["value"] = change.new_minor
            entity["price"] = price

    @staticmethod
    def _build_change(entity_type: str, group: _TargetGroup, entities: list[dict], method: str, sync_enabled: bool) -> PriceChange:
        new_minor, is_conflict, conflict_note, source_rows = group.resolve(sync_enabled=sync_enabled)
        entity_id = group.id_value or group.name_value

        if not entities:
            change = PriceChange(
                entity_type, entity_id, group.name_value, 0, new_minor, applied=False,
                reason="Not found in the downloaded menu by id or name under this scope (sheet may be stale, "
                       "the entity moved to a different item/modifier, or Local scope doesn't see it here)",
                match_method="none", match_count=0, price_scope=group.scope_used,
                conflict_note=conflict_note, source_rows=source_rows,
            )
            change._entities = []
            return change

        old_minor = (entities[0].get("price") or {}).get("value", 0)
        name = TextExtractor.plain_text(entities[0].get("name", ""))

        if new_minor == old_minor:
            change = PriceChange(
                entity_type, entity_id, name, old_minor, new_minor, applied=False,
                reason="No change", match_method=method, match_count=len(entities), price_scope=group.scope_used,
                conflict_note=conflict_note, source_rows=source_rows,
            )
            change._entities = []
            return change

        change = PriceChange(
            entity_type, entity_id, name, old_minor, new_minor, applied=True,
            match_method=method, match_count=len(entities), price_scope=group.scope_used,
            conflict_note=conflict_note, source_rows=source_rows,
        )
        change._entities = entities
        return change


def _intersect_by_name(id_hits: Optional[list[dict]], name_key: str, allow_nameless: bool = False) -> list[dict]:
    """Filter id matches to those whose live name equals the sheet name.

    Sub-modifier pointers in Grubtech menus frequently carry no name at all.
    Under the hierarchy approach the tree position already pins down the entity,
    so a nameless live entity is accepted as a match instead of being rejected.
    """
    if not id_hits or not name_key:
        return []
    result = []
    for entity in id_hits:
        live_name = TextExtractor.normalized(TextExtractor.plain_text(entity.get("name")))
        if live_name == name_key or (allow_nameless and not live_name):
            result.append(entity)
    return result
