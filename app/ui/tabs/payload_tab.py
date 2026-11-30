from __future__ import annotations

from PySide6.QtWidgets import QVBoxLayout, QWidget

from app.ui.widgets.payload_panel import PayloadPanel


class PayloadTab(QWidget):
    def __init__(self, payload_panel: PayloadPanel, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.addWidget(payload_panel, stretch=1)
