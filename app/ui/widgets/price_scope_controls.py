from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QButtonGroup, QGroupBox, QGridLayout, QLabel, QRadioButton, QVBoxLayout, QWidget,
)


class ScopeRow:
    def __init__(self, global_radio: QRadioButton, local_radio: QRadioButton) -> None:
        self.global_radio = global_radio
        self.local_radio = local_radio

    @property
    def scope(self) -> str:
        return "global" if self.global_radio.isChecked() else "local"

    @property
    def reconcile(self) -> bool:
        return False


class PriceScopeControls(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        group = QGroupBox("Price scope")
        layout = QVBoxLayout(group)
        layout.setSpacing(8)
        layout.setContentsMargins(12, 16, 12, 12)

        grid = QGridLayout()
        grid.addWidget(QLabel(""), 0, 0)
        grid.addWidget(QLabel("Global"), 0, 1, Qt.AlignHCenter)
        grid.addWidget(QLabel("Local"), 0, 2, Qt.AlignHCenter)
        grid.setColumnStretch(0, 3)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(2, 1)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(8)

        self.items = self._add_scope_row(grid, "Item prices", 1)
        self.modifiers = self._add_scope_row(grid, "Modifier prices", 2)
        self.sub_modifiers = self._add_scope_row(grid, "Sub-modifier prices", 3)
        layout.addLayout(grid)

        explanation = QLabel(
            "Global: one id/name updates every matching entity across the whole menu with the same price "
            "(bulk edit). Local: each row only updates the entity in its own category/item/modifier "
            "context, so the same id or name can carry a different price in different places."
        )
        explanation.setObjectName("sectionCaption")
        explanation.setWordWrap(True)
        layout.addWidget(explanation)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(group)

    def _add_scope_row(self, parent_layout: QGridLayout, label_text: str, row: int) -> ScopeRow:
        label = QLabel(label_text)

        global_radio = QRadioButton("Global")
        local_radio = QRadioButton("Local")
        local_radio.setChecked(True)

        button_group = QButtonGroup(self)
        button_group.addButton(global_radio)
        button_group.addButton(local_radio)

        parent_layout.addWidget(label, row, 0, Qt.AlignVCenter | Qt.AlignLeft)
        parent_layout.addWidget(global_radio, row, 1, Qt.AlignHCenter)
        parent_layout.addWidget(local_radio, row, 2, Qt.AlignHCenter)

        return ScopeRow(global_radio, local_radio)
