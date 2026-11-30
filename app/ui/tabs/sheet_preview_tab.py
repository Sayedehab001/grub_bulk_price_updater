from __future__ import annotations

from PySide6.QtWidgets import QVBoxLayout, QWidget

from app.ui.widgets.sheet_preview_table import SheetPreviewTable


class SheetPreviewTab(QWidget):
    def __init__(self, preview_table: SheetPreviewTable, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.addWidget(preview_table, stretch=1)
