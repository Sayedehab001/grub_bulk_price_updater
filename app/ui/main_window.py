from __future__ import annotations

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMainWindow, QTabWidget

from app.ui.asset_loader import AssetLoader
from app.ui.tabs.connect_tab import ConnectTab
from app.ui.tabs.documentation_tab import DocumentationTab
from app.ui.tabs.payload_tab import PayloadTab
from app.ui.tabs.sheet_preview_tab import SheetPreviewTab
from app.ui.tabs.token_details_tab import TokenDetailsTab
from app.ui.widgets.excel_workflow_panel import ExcelWorkflowPanel
from app.ui.widgets.payload_panel import PayloadPanel
from app.ui.widgets.token_panel import TokenPanel
from app.ui.widgets.token_preview_panel import TokenPreviewPanel

_WINDOW_TITLE = "Grub Bulk Price Updater by Sayed Ehab"
_MINIMUM_SIZE = (900, 600)
_DEFAULT_SIZE = (1100, 700)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._configure_window()

        self.token_panel = TokenPanel()
        self.excel_workflow_panel = ExcelWorkflowPanel()
        self.token_preview_panel = TokenPreviewPanel()
        self.payload_panel = PayloadPanel()

        self._wire_panels()
        self._build_tabs()

    def _configure_window(self) -> None:
        self.setWindowTitle(_WINDOW_TITLE)
        self.setWindowIcon(QIcon(AssetLoader.path_for("app_icon.png")))
        self.resize(*_DEFAULT_SIZE)
        self.setMinimumSize(*_MINIMUM_SIZE)

    def _wire_panels(self) -> None:
        self.excel_workflow_panel.bind_credentials(
            token_getter=lambda: self.token_panel.token,
            menu_id_getter=lambda: self.token_panel.menu_id,
            partner_id_getter=lambda: self.token_panel.partner_id,
        )
        self.token_panel.token_ready.connect(self.token_preview_panel.set_token)
        self.excel_workflow_panel.partner_id_discovered.connect(self._maybe_fill_partner_id)
        self.payload_panel.bind_credentials(
            token_getter=lambda: self.token_panel.token,
            menu_id_getter=lambda: self.token_panel.menu_id,
            partner_id_getter=lambda: self.token_panel.partner_id,
        )

    def _build_tabs(self) -> None:
        tabs = QTabWidget()
        tabs.setTabPosition(QTabWidget.North)
        tabs.setDocumentMode(True)

        tabs.addTab(ConnectTab(self.token_panel, self.excel_workflow_panel), "Connect")
        tabs.addTab(SheetPreviewTab(self.excel_workflow_panel.preview_table), "Sheet Preview")
        tabs.addTab(TokenDetailsTab(self.token_preview_panel), "Token Details")
        tabs.addTab(PayloadTab(self.payload_panel), "Get Payload")
        tabs.addTab(DocumentationTab(), "Documentation")

        self.setCentralWidget(tabs)

    def _maybe_fill_partner_id(self, partner_id: str) -> None:
        if not self.token_panel.partner_id:
            self.token_panel.partner_id_edit.setText(partner_id)
