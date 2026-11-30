from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from app.models.price_models import PriceChange, PushOptions, UpdateResult
from app.services.excel.excel_import_service import ExcelImportService
from app.services.menu_api_service import MenuApiError, MenuApiService
from app.services.price_update_service import PriceUpdateService


class PushUpdatesWorker(QObject):
    progress = Signal(int, int)
    status = Signal(str)
    item_result = Signal(object)
    partner_id_discovered = Signal(str)
    finished = Signal(bool, object, str)

    def __init__(self, sheet_path: str, token: str, partner_id: str, menu_id: str,
                 options: PushOptions | None = None):
        super().__init__()
        self._sheet_path = sheet_path
        self._token = token
        self._partner_id = partner_id
        self._menu_id = menu_id
        self._options = options or PushOptions()
        self._importer = ExcelImportService()
        self._updater = PriceUpdateService()
        self._api = MenuApiService()

    def run(self) -> None:
        try:
            sheet_rows = self._read_sheet()
            if sheet_rows is None:
                return

            payload = self._fetch_live_menu()
            self._report_diagnostics(payload, sheet_rows)

            pending_changes = self._compute_pending_changes(payload, sheet_rows)
            to_push = [change for change in pending_changes if change.applied]

            if not to_push:
                self.status.emit("No price changes detected -- nothing to push.")
                self.finished.emit(True, UpdateResult(changes=pending_changes), "")
                return

            pushed_changes, _ = self._push_with_conflict_retry(payload, sheet_rows, pending_changes)
            self.progress.emit(len(pushed_changes), len(pushed_changes))
            for change in pushed_changes:
                self.item_result.emit(change)

            self.finished.emit(True, UpdateResult(changes=pending_changes), "")
        except MenuApiError as exc:
            self.finished.emit(False, None, str(exc))
        except Exception as exc:
            self.finished.emit(False, None, f"Unexpected error: {exc}")

    def _read_sheet(self):
        self.status.emit("Reading spreadsheet...")
        _summary, sheet_rows, warnings = self._importer.read(self._sheet_path)
        for warning in warnings:
            self.status.emit(f"⚠ {warning}")

        if not sheet_rows:
            self.finished.emit(False, None, "The sheet has no data rows to read.")
            return None
        return sheet_rows

    def _fetch_live_menu(self) -> dict:
        self.status.emit("Fetching current menu from the API...")
        payload = self._api.fetch_menu(self._partner_id, self._menu_id, self._token)

        fetched_partner_id = (payload.get("menu", {}) or {}).get("partnerId")
        if fetched_partner_id:
            self.partner_id_discovered.emit(fetched_partner_id)

        return payload

    def _report_diagnostics(self, payload: dict, sheet_rows: list) -> None:
        diagnostics = self._updater.diagnose(payload, sheet_rows)

        if diagnostics.looks_structurally_broken:
            self.status.emit(
                "⚠ STRUCTURAL MISMATCH: the live menu parsed to 0 items under "
                "menu.categories[].items[]. Top-level keys in the response were: "
                f"{diagnostics.top_level_keys}. This means the JSON shape doesn't match what "
                "this app expects -- every row will show as 'not found' regardless of "
                "whether the ids are actually stale. Check the raw GET response shape "
                "before assuming ids are the problem."
            )
            return

        distinct_sheet_item_ids = len(set(row.item_id for row in sheet_rows if row.item_id))
        self.status.emit(
            f"Live menu: {diagnostics.live_item_count} item(s), {diagnostics.live_modifier_count} modifier(s), "
            f"{diagnostics.live_sub_modifier_count} sub-modifier(s). "
            f"{diagnostics.id_overlap_count}/{distinct_sheet_item_ids} "
            "sheet item identifier(s) found live by id/recipeId."
        )
        if diagnostics.duplicate_live_item_ids:
            sample = list(diagnostics.duplicate_live_item_ids.items())[:5]
            self.status.emit(
                f"⚠ {len(diagnostics.duplicate_live_item_ids)} item id(s) appear more than once in "
                f"the live menu (e.g. {sample}) -- the live menu itself has duplicated items/"
                "modifier groups; every duplicate sharing an id will be updated together."
            )

    def _compute_pending_changes(self, payload: dict, sheet_rows: list) -> list[PriceChange]:
        self.status.emit("Comparing prices...")
        self.status.emit(
            f"Entity types: items={self._options.update_items}, modifiers={self._options.update_modifiers}, "
            f"sub-modifiers={self._options.update_sub_modifiers}; validation: ids={self._options.validate_by_id}, "
            f"names={self._options.validate_by_name}, require_both={self._options.require_both_id_and_name}, "
            f"hierarchy={self._options.use_hierarchy}"
        )
        self.status.emit(
            f"Price scope: items={self._options.item_price_scope}, modifiers={self._options.modifier_price_scope}, "
            f"sub-modifiers={self._options.sub_modifier_price_scope}"
        )
        if self._options.reconcile_items or self._options.reconcile_modifiers or self._options.reconcile_sub_modifiers:
            self.status.emit(
                f"Reconcile: items={'on' if self._options.reconcile_items else 'off'}, "
                f"modifiers={'on' if self._options.reconcile_modifiers else 'off'}, "
                f"sub-modifiers={'on' if self._options.reconcile_sub_modifiers else 'off'}"
            )

        sync_report: list[str] = []
        pending_changes = self._updater.compute_changes(
            payload, sheet_rows, options=self._options, sync_report=sync_report,
        )
        for line in sync_report:
            self.status.emit(f"🔄 {line}")
        for change in pending_changes:
            self.item_result.emit(change)
        return pending_changes

    def _push_with_conflict_retry(self, payload: dict, sheet_rows: list, pending: list[PriceChange]
                                   ) -> tuple[list[PriceChange], bool]:
        to_push = [change for change in pending if change.applied]
        if not to_push:
            return to_push, False

        for change in to_push:
            self._updater.apply_one(change)

        self.status.emit(f"Pushing {len(to_push)} price change(s) in a single request...")
        try:
            self._api.push_menu(payload, self._token, on_status=self.status.emit)
            for change in to_push:
                change.pushed = True
            self.status.emit(f"✅ Pushed {len(to_push)} price change(s) successfully.")
            return to_push, True
        except MenuApiError as exc:
            if not exc.is_conflict:
                for change in to_push:
                    change.pushed = False
                body = f" -- server said: {exc.body}" if exc.body else ""
                self.status.emit(f"❌ Push failed: {exc}{body}")
                return to_push, False
            return self._retry_after_conflict(sheet_rows, to_push)

    def _retry_after_conflict(self, sheet_rows: list, to_push: list[PriceChange]) -> tuple[list[PriceChange], bool]:
        self.status.emit("⚠ Version conflict detected. Reloading the latest menu and retrying once...")
        try:
            refreshed_payload = self._api.fetch_menu(self._partner_id, self._menu_id, self._token)
            retry_sync_report: list[str] = []
            refreshed_pending = self._updater.compute_changes(
                refreshed_payload, sheet_rows, options=self._options, sync_report=retry_sync_report,
            )
            for line in retry_sync_report:
                self.status.emit(f"🔄 {line}")
            retry_to_push = [change for change in refreshed_pending if change.applied]

            if not retry_to_push:
                self.status.emit("No price changes detected after refreshing the menu.")
                return retry_to_push, False

            for change in retry_to_push:
                self._updater.apply_one(change)

            self._api.push_menu(refreshed_payload, self._token, on_status=self.status.emit)
            for change in retry_to_push:
                change.pushed = True
            self.status.emit(f"✅ Retried and pushed {len(retry_to_push)} price change(s) successfully.")
            return retry_to_push, True
        except MenuApiError as retry_exc:
            for change in to_push:
                change.pushed = False
            body = f" -- server said: {retry_exc.body}" if retry_exc.body else ""
            self.status.emit(f"❌ Push failed after retry: {retry_exc}{body}")
            return to_push, False
