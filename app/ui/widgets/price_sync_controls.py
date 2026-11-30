from __future__ import annotations

from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QGroupBox, QHBoxLayout, QLabel, QRadioButton, QVBoxLayout, QWidget,
)


class SyncRow:
    def __init__(self, checkbox: QCheckBox, global_radio: QRadioButton, local_radio: QRadioButton):
        self.checkbox = checkbox
        self.global_radio = global_radio
        self.local_radio = local_radio

    @property
    def enabled(self) -> bool:
        return self.checkbox.isChecked()

    @property
    def mode(self) -> str:
        return "global" if self.global_radio.isChecked() else "local"


class PriceSyncControls(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._button_groups: list[QButtonGroup] = []
        self._build_ui()

    def _build_ui(self) -> None:
        group = QGroupBox("Sheet sync options")
        layout = QVBoxLayout(group)
        layout.setSpacing(8)
        layout.setContentsMargins(12, 16, 12, 12)

        header_row = QHBoxLayout()
        header_row.addWidget(QLabel("Enable"))
        header_row.addStretch(1)
        header_row.addWidget(QLabel("Mode"))
        layout.addLayout(header_row)

        self.items = self._add_sync_row(layout, "Sync item prices")
        self.modifiers = self._add_sync_row(layout, "Sync modifier prices")
        self.sub_modifiers = self._add_sync_row(layout, "Sync sub-modifier prices")

        explanation = QLabel("Global: first occurrence across entire sheet. Local: first occurrence per item/modifier scope.")
        explanation.setObjectName("sectionCaption")
        explanation.setWordWrap(True)
        layout.addWidget(explanation)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(group)

    def _add_sync_row(self, parent_layout: QVBoxLayout, label_text: str) -> SyncRow:
        row_layout = QHBoxLayout()

        checkbox = QCheckBox(label_text)

        global_radio = QRadioButton("Global")
        local_radio = QRadioButton("Local")
        global_radio.setChecked(True)
        global_radio.setEnabled(False)
        local_radio.setEnabled(False)

        button_group = QButtonGroup(self)
        button_group.addButton(global_radio)
        button_group.addButton(local_radio)
        self._button_groups.append(button_group)

        checkbox.toggled.connect(
            lambda checked, g=global_radio, l=local_radio: (g.setEnabled(checked), l.setEnabled(checked))
        )

        row_layout.addWidget(checkbox)
        row_layout.addStretch(1)
        row_layout.addWidget(global_radio)
        row_layout.addWidget(local_radio)
        parent_layout.addLayout(row_layout)

        return SyncRow(checkbox, global_radio, local_radio)
