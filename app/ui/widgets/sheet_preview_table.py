from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QHeaderView, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from app.config import SheetConfig

_COLUMN_WIDTHS = {
    name: (220 if ("Name" in name or "Description" in name) else 150)
    for name in SheetConfig.COLUMNS
}

_ROWS_PER_CHUNK = 300

_ROW_FIELDS = (
    "category_name", "category_id",
    "item_name", "item_id", "item_external_id", "item_description", "item_price_major",
    "modifier_group_name", "modifier_group_id",
    "modifier_name", "modifier_id", "modifier_external_id", "modifier_price_major",
    "sub_modifier_group_name", "sub_modifier_group_id",
    "sub_modifier_name", "sub_modifier_id", "sub_modifier_external_id", "sub_modifier_price_major",
)


class SheetPreviewTable(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pending_rows: list = []
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.table = QTableWidget(0, len(SheetConfig.COLUMNS))
        self.table.setHorizontalHeaderLabels(SheetConfig.COLUMNS)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        for index, name in enumerate(SheetConfig.COLUMNS):
            self.table.setColumnWidth(index, _COLUMN_WIDTHS[name])

        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.ExtendedSelection)
        self.table.setCornerButtonEnabled(False)
        self.table.verticalHeader().setVisible(False)
        self.table.setWordWrap(False)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.DefaultContextMenu)
        self.table.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.table.setTabKeyNavigation(False)
        self.table.setHorizontalScrollMode(QTableWidget.ScrollPerPixel)
        self.table.setVerticalScrollMode(QTableWidget.ScrollPerPixel)

        layout.addWidget(self.table)

    def set_rows(self, rows: list) -> None:
        self._pending_rows = list(enumerate(rows))
        self.table.setRowCount(len(rows))
        self.table.setUpdatesEnabled(False)
        self.table.setSortingEnabled(False)
        self._populate_next_chunk()

    def _populate_next_chunk(self) -> None:
        chunk = self._pending_rows[:_ROWS_PER_CHUNK]
        self._pending_rows = self._pending_rows[_ROWS_PER_CHUNK:]

        for row_index, row in chunk:
            for column_index, field_name in enumerate(_ROW_FIELDS):
                value = getattr(row, field_name, "") or ""
                item = QTableWidgetItem(self._format_value(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row_index, column_index, item)

        if self._pending_rows:
            QTimer.singleShot(0, self._populate_next_chunk)
        else:
            self.table.setUpdatesEnabled(True)

    @staticmethod
    def _format_value(value) -> str:
        if isinstance(value, float):
            return f"{value:.2f}"
        return str(value)
