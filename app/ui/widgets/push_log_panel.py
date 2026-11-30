from __future__ import annotations

from PySide6.QtWidgets import (
    QGroupBox, QHBoxLayout, QLabel, QProgressBar, QPushButton, QSizePolicy, QTextEdit, QVBoxLayout, QWidget,
)

from app.models.price_models import PriceChange, UpdateResult
from app.ui.theme import ButtonRole

_LOGGED_STATUS_PREFIXES = ("⚠", "✅", "❌", "🔄", "Live menu:", "Reconcile:", "Entity types:", "Price scope:")


class PushLogPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        group = QGroupBox("3 · Push price updates")
        layout = QVBoxLayout(group)
        layout.setSpacing(8)
        layout.setContentsMargins(12, 16, 12, 12)

        layout.addLayout(self._build_push_row())
        layout.addWidget(self.push_progress)

        self.status_label = QLabel("Load a sheet to begin.")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setPlaceholderText("Live push log will appear here as each item is compared...")
        self.log.setMinimumHeight(140)
        self.log.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.log, stretch=1)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(group, stretch=1)

    def _build_push_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        self.push_btn = QPushButton("Push Price Updates")
        self.push_btn.setProperty("class", ButtonRole.SUCCESS)
        self.push_btn.setEnabled(False)
        row.addWidget(self.push_btn)
        row.addStretch(1)

        self.push_progress = QProgressBar()
        self.push_progress.setValue(0)
        return row

    def reset_for_new_run(self) -> None:
        self.push_progress.setValue(0)
        self.log.clear()
        self.status_label.setText("Starting...")

    def set_progress(self, done: int, total: int) -> None:
        percent = int(done / total * 100) if total else 0
        self.push_progress.setValue(percent)

    def append_status(self, text: str) -> None:
        self.status_label.setText(text)
        if text.startswith(_LOGGED_STATUS_PREFIXES) or "STRUCTURAL MISMATCH" in text:
            self.log.append(text)

    def report_item_result(self, change: PriceChange) -> None:
        matched_via = self._describe_match(change)
        duplicate_note = self._describe_duplicate_matches(change)

        if change.applied:
            self.log.append(self._describe_applied_change(change, matched_via, duplicate_note))
        elif change.reason and change.reason != "No change":
            rows_note = f" [sheet row(s): {', '.join(str(r) for r in change.source_rows)}]" if change.source_rows else ""
            self.log.append(f"⚠ [{change.entity_type}] {change.entity_id}: {change.reason} ({matched_via}){rows_note}")

        if change.conflict_note:
            self.log.append(f"⚠ [{change.entity_type}] {change.name or change.entity_id}: {change.conflict_note}")

    @staticmethod
    def _describe_duplicate_matches(change: PriceChange) -> str:
        if change.match_count <= 1:
            return ""
        if change.price_scope == "local":
            return (
                f" [⚠ {change.match_count}x matched under Local scope -- the live menu has more than one "
                "entity with this id/name in this same category/item/modifier context; all of them got "
                "this price]"
            )
        return f" [{change.match_count}x matched under Global scope -- same price applied to all of them]"

    @staticmethod
    def _describe_match(change: PriceChange) -> str:
        entity_labels = {"modifier": "modifier", "sub_modifier": "sub-modifier", "item": "item"}
        entity_label = entity_labels.get(change.entity_type, "entity")

        if change.match_method == "id+category":
            return "matched by itemId + categoryId"
        if change.match_method.startswith("id"):
            id_labels = {"modifier": "modifierId", "sub_modifier": "sub-modifier ID", "item": "recipeId"}
            qualifier = change.match_method[len("id"):].strip()
            suffix = f" {qualifier}" if qualifier else ""
            return f"matched by {id_labels.get(change.entity_type, 'id')}{suffix}"
        if change.match_method.startswith("name"):
            qualifier = change.match_method[len("name"):].strip()
            suffix = f" {qualifier}" if qualifier else ""
            return f"matched by {entity_label} name{suffix}: {change.name or change.entity_id}"
        return "no recipeId/modifierId/name match found"

    @staticmethod
    def _describe_applied_change(change: PriceChange, matched_via: str, duplicate_note: str) -> str:
        label = f"[{change.entity_type}] {change.name or change.entity_id}: {change.old_minor} → {change.new_minor} ({matched_via}){duplicate_note}"
        if change.pushed is None:
            return f"✅ {label}"
        if change.pushed:
            return f"✅ {label} -- pushed"
        return f"❌ {label} -- PUSH FAILED (see above)"

    def report_finished(self, result: UpdateResult) -> None:
        self.push_progress.setValue(100)
        self.log.append(
            f"\n— Done: {result.applied_count} price(s) updated, {result.skipped_count} skipped/unchanged. —"
        )
        self.status_label.setText(
            f"Done. {result.applied_count} price(s) updated, {result.skipped_count} skipped/unchanged."
        )
