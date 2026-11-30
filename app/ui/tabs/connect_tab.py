from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QScrollArea, QSplitter, QSizePolicy, QVBoxLayout, QWidget

from app.ui.widgets.excel_workflow_panel import ExcelWorkflowPanel
from app.ui.widgets.token_panel import TokenPanel


class ConnectTab(QWidget):
    def __init__(self, token_panel: TokenPanel, excel_workflow_panel: ExcelWorkflowPanel, parent=None):
        super().__init__(parent)
        self._build_ui(token_panel, excel_workflow_panel)

    def _build_ui(self, token_panel: TokenPanel, excel_workflow_panel: ExcelWorkflowPanel) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        left_container = QWidget()
        left_layout = QVBoxLayout(left_container)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(10)
        left_layout.addWidget(token_panel)
        left_layout.addWidget(excel_workflow_panel.options_panel)
        left_layout.addStretch(1)

        left_container.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        # Scrollable left column: the Step 1 + Step 2 panels are taller than the
        # window, so wrap them in a scroll area instead of clipping them.
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setFrameShape(QFrame.NoFrame)
        left_scroll.setWidget(left_container)
        left_scroll.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        main_splitter = QSplitter(Qt.Horizontal)
        main_splitter.addWidget(left_scroll)
        main_splitter.addWidget(excel_workflow_panel.log_panel)
        main_splitter.setChildrenCollapsible(False)
        # Equal stretch keeps the two panes at half/half as the window resizes.
        main_splitter.setStretchFactor(0, 1)
        main_splitter.setStretchFactor(1, 1)
        # Start split right down the middle: the left (options) and right (log)
        # panes each take roughly half of the window.
        main_splitter.setSizes([500, 500])

        layout.addWidget(main_splitter)
