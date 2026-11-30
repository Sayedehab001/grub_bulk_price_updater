from __future__ import annotations

import os

from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import QMessageBox, QWidget

from app.models.price_models import PriceChange, PushOptions, UpdateResult
from app.ui.widgets.push_log_panel import PushLogPanel
from app.ui.widgets.sheet_preview_table import SheetPreviewTable
from app.ui.widgets.update_options_panel import UpdateOptionsPanel
from app.workers.load_sheet_worker import LoadSheetWorker
from app.workers.push_updates_worker import PushUpdatesWorker


class ExcelWorkflowPanel(QWidget):
    partner_id_discovered = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._load_thread: QThread | None = None
        self._load_worker: LoadSheetWorker | None = None
        self._push_thread: QThread | None = None
        self._push_worker: PushUpdatesWorker | None = None

        self._token_getter = lambda: ""
        self._menu_id_getter = lambda: ""
        self._partner_id_getter = lambda: ""

        self.options_panel = UpdateOptionsPanel()
        self.log_panel = PushLogPanel()
        self.preview_table = SheetPreviewTable()

        self._wire_events()

    def bind_credentials(self, token_getter, menu_id_getter, partner_id_getter) -> None:
        self._token_getter = token_getter
        self._menu_id_getter = menu_id_getter
        self._partner_id_getter = partner_id_getter

    def _wire_events(self) -> None:
        self.options_panel.load_sheet_btn.clicked.connect(self.on_load_sheet)
        self.log_panel.push_btn.clicked.connect(self.on_push)

    def on_load_sheet(self) -> None:
        path = self.options_panel.prompt_for_sheet_path(self)
        if not path:
            return

        self.options_panel.load_sheet_btn.setEnabled(False)
        self.log_panel.push_btn.setEnabled(False)
        self.options_panel.load_progress.setValue(0)
        self.preview_table.table.setRowCount(0)
        self.options_panel.sheet_path_label.setText(f"Reading {os.path.basename(path)}...")

        self._load_thread = QThread()
        self._load_worker = LoadSheetWorker(path)
        self._load_worker.moveToThread(self._load_thread)
        self._load_thread.started.connect(self._load_worker.run)
        self._load_worker.status.connect(self.options_panel.sheet_path_label.setText)
        self._load_worker.progress.connect(self._on_load_progress)
        self._load_worker.finished.connect(self._on_load_finished)
        self._load_worker.finished.connect(self._load_thread.quit)
        self._load_worker.finished.connect(self._load_worker.deleteLater)
        self._load_thread.finished.connect(self._load_thread.deleteLater)
        self._load_thread.start()

    def _on_load_progress(self, done: int, total: int) -> None:
        percent = int(done / total * 100) if total else 0
        self.options_panel.load_progress.setValue(percent)

    def _on_load_finished(self, success: bool, summary, rows_and_warnings, error: str) -> None:
        self.options_panel.load_sheet_btn.setEnabled(True)
        if not success:
            QMessageBox.warning(self, "Could not read sheet", error)
            self.options_panel.sheet_path_label.setText("No sheet loaded.")
            return

        rows, warnings = rows_and_warnings
        if not rows:
            QMessageBox.warning(self, "Empty sheet", "No data rows were found in this sheet.")
            return

        if warnings:
            self._warn_about_unreadable_rows(warnings)

        self.options_panel.load_progress.setValue(100)
        self.preview_table.set_rows(rows)

        sheet_name = os.path.basename(self.options_panel.sheet_path or "")
        self.options_panel.sheet_path_label.setText(f"{sheet_name} -- {len(rows)} row(s)")
        self.log_panel.push_btn.setEnabled(True)
        self.log_panel.status_label.setText(f"Loaded {len(rows)} row(s). Ready to push.")

    def _warn_about_unreadable_rows(self, warnings: list[str]) -> None:
        preview = "\n".join(warnings[:10])
        overflow_note = f"\n...and {len(warnings) - 10} more." if len(warnings) > 10 else ""
        QMessageBox.warning(
            self, "Some rows had unreadable prices",
            f"{len(warnings)} row(s) had a price that couldn't be read and were left "
            f"unchanged instead of being zeroed out:\n\n{preview}{overflow_note}",
        )

    def on_push(self) -> None:
        token = self._token_getter()
        menu_id = self._menu_id_getter()
        partner_id = self._partner_id_getter()

        if not self.options_panel.sheet_path:
            QMessageBox.warning(self, "No sheet loaded", "Load a price sheet first (Step 2).")
            return
        if not token:
            QMessageBox.warning(self, "No token", "Get a token first (Step 1).")
            return
        if not menu_id:
            QMessageBox.warning(self, "No menu ID", "Enter a Menu ID first (Step 1).")
            return
        if not partner_id:
            QMessageBox.warning(self, "No Partner ID", "Enter a Partner ID first (Step 1).")
            return

        confirmation = QMessageBox.question(
            self, "Confirm push",
            "This fetches the current live menu and overwrites prices that differ "
            "from your sheet, then pushes it back to GrubCenter. Continue?",
        )
        if confirmation != QMessageBox.Yes:
            return

        self.log_panel.push_btn.setEnabled(False)
        self.log_panel.reset_for_new_run()

        push_options = self.options_panel.read_push_options()
        self._start_push_worker(token, partner_id, menu_id, push_options)

    def _start_push_worker(self, token: str, partner_id: str, menu_id: str, push_options: PushOptions) -> None:
        self._push_thread = QThread()
        self._push_worker = PushUpdatesWorker(
            self.options_panel.sheet_path, token, partner_id, menu_id, options=push_options,
        )
        self._push_worker.moveToThread(self._push_thread)
        self._push_thread.started.connect(self._push_worker.run)
        self._push_worker.status.connect(self.log_panel.append_status)
        self._push_worker.progress.connect(self.log_panel.set_progress)
        self._push_worker.item_result.connect(self._on_item_result)
        self._push_worker.partner_id_discovered.connect(self.partner_id_discovered.emit)
        self._push_worker.finished.connect(self._on_push_finished)
        self._push_worker.finished.connect(self._push_thread.quit)
        self._push_worker.finished.connect(self._push_worker.deleteLater)
        self._push_thread.finished.connect(self._push_thread.deleteLater)
        self._push_thread.start()

    def _on_item_result(self, change: PriceChange) -> None:
        self.log_panel.report_item_result(change)

    def _on_push_finished(self, success: bool, result: UpdateResult | None, error: str) -> None:
        self.log_panel.push_btn.setEnabled(True)
        if not success:
            QMessageBox.warning(self, "Push failed", error)
            self.log_panel.status_label.setText(f"⚠ {error}")
            return

        self.log_panel.report_finished(result)
