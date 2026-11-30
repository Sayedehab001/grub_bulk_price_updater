from __future__ import annotations

import json

from PySide6.QtCore import QThread
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QFileDialog, QGroupBox, QHBoxLayout, QLabel, QMessageBox, QPlainTextEdit,
    QPushButton, QVBoxLayout, QWidget,
)

try:
    from PySide6.QtWidgets import QApplication
except ImportError:
    QApplication = None

from app.ui.theme import ButtonRole
from app.workers.payload_fetch_worker import PayloadFetchWorker


class PayloadPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._thread: QThread | None = None
        self._worker: PayloadFetchWorker | None = None
        self._payload: dict | None = None

        self._token_getter = lambda: ""
        self._menu_id_getter = lambda: ""
        self._partner_id_getter = lambda: ""

        self._build_ui()

    def bind_credentials(self, token_getter, menu_id_getter, partner_id_getter) -> None:
        self._token_getter = token_getter
        self._menu_id_getter = menu_id_getter
        self._partner_id_getter = partner_id_getter

    def _build_ui(self) -> None:
        group = QGroupBox("Get JSON payload")
        layout = QVBoxLayout(group)
        layout.setSpacing(10)
        layout.setContentsMargins(12, 16, 12, 12)

        intro = QLabel(
            "Fetches the current live menu JSON using the token/menu ID/partner ID from Step 1, "
            "so you can preview or copy the exact payload the app would diff against."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        layout.addLayout(self._build_action_row())

        self.status_label = QLabel("Not fetched yet.")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setPlaceholderText("Fetched JSON payload will appear here...")
        self.preview.setFont(QFont("Courier New", 10))
        layout.addWidget(self.preview, stretch=1)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(group, stretch=1)

    def _build_action_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)

        self.fetch_btn = QPushButton("Fetch Payload")
        self.fetch_btn.setProperty("class", ButtonRole.INFO)
        self.fetch_btn.clicked.connect(self.on_fetch)

        self.copy_btn = QPushButton("Copy to Clipboard")
        self.copy_btn.setEnabled(False)
        self.copy_btn.clicked.connect(self.on_copy)

        self.save_btn = QPushButton("Save As...")
        self.save_btn.setEnabled(False)
        self.save_btn.clicked.connect(self.on_save)

        row.addWidget(self.fetch_btn)
        row.addWidget(self.copy_btn)
        row.addWidget(self.save_btn)
        row.addStretch(1)
        return row

    def on_fetch(self) -> None:
        token = self._token_getter()
        menu_id = self._menu_id_getter()
        partner_id = self._partner_id_getter()

        if not token:
            QMessageBox.warning(self, "No token", "Get a token first (Step 1).")
            return
        if not menu_id:
            QMessageBox.warning(self, "No menu ID", "Enter a Menu ID first (Step 1).")
            return
        if not partner_id:
            QMessageBox.warning(self, "No Partner ID", "Enter a Partner ID first (Step 1).")
            return

        self.fetch_btn.setEnabled(False)
        self.copy_btn.setEnabled(False)
        self.save_btn.setEnabled(False)
        self.status_label.setText("Fetching menu payload...")

        self._thread = QThread()
        self._worker = PayloadFetchWorker(partner_id, menu_id, token)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_finished)
        self._worker.finished.connect(self._thread.quit)
        self._worker.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def _on_finished(self, success: bool, payload, error: str) -> None:
        self.fetch_btn.setEnabled(True)
        if not success:
            self.status_label.setText(f"⚠ {error}")
            QMessageBox.warning(self, "Fetch failed", error)
            return

        self._payload = payload
        pretty = json.dumps(payload, indent=2, ensure_ascii=False)
        self.preview.setPlainText(pretty)
        self.copy_btn.setEnabled(True)
        self.save_btn.setEnabled(True)

        menu = (payload.get("menu") or {}) if isinstance(payload, dict) else {}
        categories = menu.get("categories", [])
        item_count = sum(len(category.get("items", [])) for category in categories)
        self.status_label.setText(
            f"Fetched. {len(categories)} categor(y/ies), {item_count} item(s)."
        )

    def on_copy(self) -> None:
        if not self.preview.toPlainText():
            return
        clipboard = QApplication.clipboard() if QApplication else None
        if clipboard is None:
            QMessageBox.warning(self, "Clipboard unavailable", "Could not access the system clipboard.")
            return
        clipboard.setText(self.preview.toPlainText())
        self.status_label.setText("Copied payload to clipboard.")

    def on_save(self) -> None:
        if self._payload is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save payload", "payload.json", "JSON Files (*.json)")
        if not path:
            return
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(self._payload, handle, indent=2, ensure_ascii=False)
        self.status_label.setText(f"Saved to {path}.")
