from __future__ import annotations

from PySide6.QtCore import QSettings, Qt, QThread, Signal
from PySide6.QtWidgets import (
    QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QSizePolicy, QVBoxLayout, QWidget,
)

from app.config import AuthConfig
from app.services.auth.browser_discovery_service import BrowserDiscoveryService
from app.services.auth.token_validator import TokenValidator
from app.ui.theme import ButtonRole
from app.workers.token_fetch_worker import TokenFetchWorker


class TokenPanel(QWidget):
    token_ready = Signal(str)
    menu_id_changed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.settings = QSettings("GrubTech", "BulkPriceUpdater")
        self.browsers = BrowserDiscoveryService().discover()
        self._thread: QThread | None = None
        self._worker: TokenFetchWorker | None = None
        self._token = ""
        self._build_ui()

        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    @property
    def token(self) -> str:
        return self._token

    @property
    def menu_id(self) -> str:
        return self.menu_id_edit.text().strip()

    @property
    def partner_id(self) -> str:
        return self.partner_id_edit.text().strip()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(12)
        # layout.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        layout.addWidget(self._build_credentials_group())
        layout.addLayout(self._build_action_row())

        self.status_label = QLabel("Ready.")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        layout.addStretch(1)

    def _build_credentials_group(self) -> QGroupBox:
        group = QGroupBox("1 · Connect to Grubtech")
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignLeft)
        form.setFormAlignment(Qt.AlignTop)
        form.setContentsMargins(12, 14, 12, 10)
        form.setSpacing(8)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        form.setSizeConstraint(QFormLayout.SetDefaultConstraint)

        self.browser_combo = QComboBox()
        if self.browsers:
            self.browser_combo.addItems(self.browsers.keys())
        else:
            self.browser_combo.addItem("No supported browser found")
            self.browser_combo.setEnabled(False)
        form.addRow("Browser:", self.browser_combo)

        self.profile_combo = QComboBox()
        self.profile_combo.addItems(AuthConfig.PROFILE_CHOICES)
        form.addRow("Profile:", self.profile_combo)

        self.menu_id_edit = QLineEdit()
        self.menu_id_edit.setPlaceholderText("e.g. 63298dfa24a5a4228550c37f")
        self.menu_id_edit.textChanged.connect(lambda text: self.menu_id_changed.emit(text.strip()))
        form.addRow("Menu ID:", self.menu_id_edit)

        self.partner_id_edit = QLineEdit()
        self.partner_id_edit.setPlaceholderText("e.g. 625faafe2edd6a448cdb1b50 (menu.partnerId)")
        self.partner_id_edit.setText(self.settings.value("last_partner_id", ""))
        self.partner_id_edit.textChanged.connect(lambda text: self.settings.setValue("last_partner_id", text.strip()))
        form.addRow("Partner ID:", self.partner_id_edit)

        self.email_edit = QLineEdit()
        self.email_edit.setPlaceholderText("e.g. name@grubtech.com")
        self.email_edit.setText(self.settings.value("last_email", ""))
        self.email_edit.textChanged.connect(lambda text: self.settings.setValue("last_email", text.strip()))
        form.addRow("Email:", self.email_edit)

        group.setLayout(form)
        return group

    def _build_action_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)

        self.get_token_btn = QPushButton("Get Token")
        self.get_token_btn.setProperty("class", ButtonRole.SUCCESS)
        self.get_token_btn.clicked.connect(self.on_get_token)

        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setProperty("class", ButtonRole.DANGER)
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self.on_stop)

        row.addWidget(self.get_token_btn)
        row.addWidget(self.stop_btn)
        row.addStretch(1)
        return row

    def _set_busy(self, busy: bool) -> None:
        self.get_token_btn.setEnabled(not busy)
        self.stop_btn.setEnabled(busy)

    def on_get_token(self) -> None:
        browser = self.browsers.get(self.browser_combo.currentText())
        if not browser:
            self.status_label.setText("⚠ No supported browser detected on this machine.")
            return
        if not self.menu_id or not self.partner_id or not self.email_edit.text().strip():
            self.status_label.setText("⚠ Menu ID, Partner ID and Email are all required.")
            return

        menu_url = AuthConfig.MENU_ADMIN_URL + self.menu_id
        self._set_busy(True)
        self.status_label.setText("Starting...")

        self._thread = QThread()
        self._worker = TokenFetchWorker(
            browser=browser,
            profile_label=self.profile_combo.currentText(),
            email=self.email_edit.text().strip(),
            partner_id=self.partner_id,
            menu_url=menu_url,
        )
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.status.connect(self.status_label.setText)
        self._worker.finished.connect(self._on_finished)
        self._worker.finished.connect(self._thread.quit)
        self._worker.finished.connect(self._worker.deleteLater)
        self._thread.finished.connect(self._thread.deleteLater)
        self._thread.start()

    def on_stop(self) -> None:
        if self._worker:
            self._worker.stop()
            self.status_label.setText("Stopping...")

    def _on_finished(self, success: bool, result, error: str) -> None:
        self._set_busy(False)
        if not success:
            self.status_label.setText(error if error == "Stopped." else f"⚠ {error}")
            return

        validation = TokenValidator.validate(result.token, self.partner_id, self.email_edit.text().strip())
        self._token = result.token

        if validation.error:
            self.status_label.setText(f"Token retrieved, but not validated: {validation.error}")
        elif validation.is_valid:
            self.status_label.setText("✅ Token retrieved and valid for this account/email.")
        else:
            self.status_label.setText(
                f"⚠ Token belongs to {validation.actual_email}, expected {validation.expected_email}."
            )

        self.token_ready.emit(self._token)
