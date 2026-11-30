from __future__ import annotations

from PySide6.QtWidgets import QVBoxLayout, QWidget

from app.ui.widgets.token_preview_panel import TokenPreviewPanel


class TokenDetailsTab(QWidget):
    def __init__(self, token_preview_panel: TokenPreviewPanel, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(token_preview_panel)
