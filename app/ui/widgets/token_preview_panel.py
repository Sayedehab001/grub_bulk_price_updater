from __future__ import annotations

import json
from datetime import datetime, timezone

from PySide6.QtWidgets import QFormLayout, QGroupBox, QLabel, QTextEdit, QVBoxLayout, QWidget

try:
    import jwt
except ImportError:
    jwt = None


class TimestampFormatter:
    @staticmethod
    def format(value) -> str:
        if value is None:
            return "—"
        try:
            return datetime.fromtimestamp(int(value), tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        except (TypeError, ValueError, OSError):
            return str(value)


class TokenPreviewPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        layout.addWidget(self._build_summary_group())
        layout.addWidget(self._build_claims_group(), stretch=1)

    def _build_summary_group(self) -> QGroupBox:
        group = QGroupBox("Current token")
        form = QFormLayout()
        form.setContentsMargins(12, 16, 12, 12)
        form.setSpacing(8)

        self.validity_label = QLabel("No token loaded yet.")
        form.addRow("Status:", self.validity_label)

        self.email_label = QLabel("—")
        form.addRow("Email:", self.email_label)

        self.sub_label = QLabel("—")
        form.addRow("Subject (sub):", self.sub_label)

        self.issued_label = QLabel("—")
        form.addRow("Issued at:", self.issued_label)

        self.expires_label = QLabel("—")
        form.addRow("Expires at:", self.expires_label)

        self.issuer_label = QLabel("—")
        form.addRow("Issuer:", self.issuer_label)

        self.audience_label = QLabel("—")
        form.addRow("Audience / Client ID:", self.audience_label)

        group.setLayout(form)
        return group

    def _build_claims_group(self) -> QGroupBox:
        group = QGroupBox("Raw claims (decoded, not re-verified)")
        layout = QVBoxLayout()
        layout.setContentsMargins(12, 16, 12, 12)

        self.raw_view = QTextEdit()
        self.raw_view.setReadOnly(True)
        self.raw_view.setPlaceholderText("Get a token in the Connect tab to see its claims here.")
        layout.addWidget(self.raw_view)

        group.setLayout(layout)
        return group

    def set_token(self, token: str) -> None:
        if not token:
            return
        if jwt is None:
            self.validity_label.setText("⚠ PyJWT not installed -- run: pip install PyJWT")
            return

        try:
            claims = jwt.decode(token, options={"verify_signature": False})
        except Exception as exc:
            self.validity_label.setText(f"⚠ Could not decode token: {exc}")
            self.raw_view.setPlainText(token)
            return

        self._populate_summary(claims)
        self.raw_view.setPlainText(json.dumps(claims, indent=2, ensure_ascii=False))

    def _populate_summary(self, claims: dict) -> None:
        self.email_label.setText(claims.get("email", "—"))
        self.sub_label.setText(claims.get("sub", "—"))
        self.issuer_label.setText(claims.get("iss", "—"))
        self.audience_label.setText(str(claims.get("aud") or claims.get("client_id") or "—"))

        issued_at = claims.get("iat")
        expires_at = claims.get("exp")
        self.issued_label.setText(TimestampFormatter.format(issued_at))
        self.expires_label.setText(TimestampFormatter.format(expires_at))

        self.validity_label.setText(self._validity_text(expires_at))

    @staticmethod
    def _validity_text(expires_at) -> str:
        if expires_at is None:
            return "⚠ Token has no exp claim -- can't determine validity"

        now = datetime.now(timezone.utc).timestamp()
        if now >= expires_at:
            return "❌ Expired"

        remaining_seconds = int(expires_at - now)
        return f"✅ Valid (expires in {remaining_seconds // 60} min {remaining_seconds % 60} sec)"
