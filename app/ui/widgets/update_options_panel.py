from __future__ import annotations

from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QFileDialog, QGroupBox, QHBoxLayout, QLabel,
    QProgressBar, QPushButton, QRadioButton, QVBoxLayout, QWidget,
)

from app.models.price_models import PushOptions
from app.ui.theme import ButtonRole
from app.ui.widgets.price_scope_controls import PriceScopeControls


class ValidationModeSelector(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        group = QGroupBox("Validation mode")
        layout = QVBoxLayout(group)
        layout.setContentsMargins(12, 14, 12, 10)
        layout.setSpacing(6)

        row = QHBoxLayout()
        row.addWidget(QLabel("Match strategy:"))
        self.id_radio = QRadioButton("ID")
        self.id_radio.setToolTip("Match entities by their ID only (Item ID / Modifier ID).")
        self.name_radio = QRadioButton("Name")
        self.name_radio.setToolTip("Match entities by their name only.")
        self.both_radio = QRadioButton("Both")
        self.both_radio.setToolTip("Require both ID and name to match the same entity.")
        self._match_strategy_group = QButtonGroup(self)
        self._match_strategy_group.addButton(self.id_radio)
        self._match_strategy_group.addButton(self.name_radio)
        self._match_strategy_group.addButton(self.both_radio)
        self.id_radio.setChecked(True)
        row.addWidget(self.id_radio)
        row.addWidget(self.name_radio)
        row.addWidget(self.both_radio)
        row.addStretch(1)
        layout.addLayout(row)

        hint = QLabel(
            "ID: by ID only · Name: by name only · Both: ID and name must both match. "
            "Global scope searches the whole menu; Local searches only the row's own context."
        )
        hint.setObjectName("sectionCaption")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.use_hierarchy_cb = QCheckBox("Hierarchy approach (validate against full item tree)")
        self.use_hierarchy_cb.setToolTip(
            "Validates each row against its full root chain, from the leaf all the way "
            "up to the category:\n"
            "  · sub-modifier  -> category -> item -> modifier group -> modifier -> sub-modifier group\n"
            "  · modifier      -> category -> item -> modifier group\n"
            "  · item          -> category\n"
            "Works only with Local scope, so the same ID at different positions in the tree "
            "can carry different prices. Enabling it switches all scopes to Local."
        )
        layout.addWidget(self.use_hierarchy_cb)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(group)

    @property
    def validate_by_id(self) -> bool:
        return self.id_radio.isChecked() or self.both_radio.isChecked()

    @property
    def validate_by_name(self) -> bool:
        return self.name_radio.isChecked() or self.both_radio.isChecked()

    @property
    def require_both_id_and_name(self) -> bool:
        return self.both_radio.isChecked()

    @property
    def use_hierarchy(self) -> bool:
        return self.use_hierarchy_cb.isChecked()


class UpdateOptionsPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._sheet_path: str | None = None
        self._build_ui()

    @property
    def sheet_path(self) -> str | None:
        return self._sheet_path

    def _build_ui(self) -> None:
        group = QGroupBox("2 · Load your edited price sheet and update options")
        layout = QVBoxLayout(group)
        layout.setSpacing(8)
        layout.setContentsMargins(12, 14, 12, 10)

        layout.addLayout(self._build_load_row())
        layout.addWidget(self.load_progress)
        layout.addLayout(self._build_scope_row())

        self.validation_selector = ValidationModeSelector()
        layout.addWidget(self.validation_selector)

        self.scope_controls = PriceScopeControls()
        layout.addWidget(self.scope_controls)

        self.hierarchy_note = QLabel(
            "Hierarchy approach is on: every entity is validated against its full root chain "
            "and all price scopes are fixed to Local, so the same ID can hold different prices "
            "in different parts of the menu. Sub-modifiers in the live menu often have no name, "
            "so prefer the ID or Both strategy (Both still matches a nameless live entity by ID)."
        )
        self.hierarchy_note.setObjectName("sectionCaption")
        self.hierarchy_note.setWordWrap(True)
        self.hierarchy_note.setVisible(False)
        layout.addWidget(self.hierarchy_note)

        self.validation_selector.use_hierarchy_cb.toggled.connect(self._on_hierarchy_toggled)

        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.addWidget(group)
        outer_layout.addStretch(1)

    def _on_hierarchy_toggled(self, checked: bool) -> None:
        for row in (self.scope_controls.items, self.scope_controls.modifiers, self.scope_controls.sub_modifiers):
            row.local_radio.setChecked(True)
            row.global_radio.setEnabled(not checked)
        self.hierarchy_note.setVisible(checked)

    def _build_load_row(self) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(8)

        self.load_sheet_btn = QPushButton("Load Sheet")
        self.load_sheet_btn.setProperty("class", ButtonRole.INFO)

        self.sheet_path_label = QLabel("No sheet loaded.")
        self.sheet_path_label.setObjectName("statusLabel")

        row.addWidget(self.load_sheet_btn)
        row.addWidget(self.sheet_path_label, stretch=1)

        self.load_progress = QProgressBar()
        self.load_progress.setValue(0)

        return row

    def _build_scope_row(self) -> QHBoxLayout:
        row = QHBoxLayout()

        self.update_items_cb = QCheckBox("Update item prices")
        self.update_items_cb.setChecked(True)
        self.update_modifiers_cb = QCheckBox("Update modifier prices")
        self.update_modifiers_cb.setChecked(True)
        self.update_sub_modifiers_cb = QCheckBox("Update sub-modifier prices")
        self.update_sub_modifiers_cb.setChecked(True)

        row.addWidget(self.update_items_cb)
        row.addWidget(self.update_modifiers_cb)
        row.addWidget(self.update_sub_modifiers_cb)
        return row

    def prompt_for_sheet_path(self, parent: QWidget) -> str | None:
        path, _ = QFileDialog.getOpenFileName(parent, "Load price sheet", "", "Excel Files (*.xlsx)")
        if path:
            self._sheet_path = path
        return path or None

    def read_push_options(self) -> PushOptions:
        return PushOptions(
            update_items=self.update_items_cb.isChecked(),
            update_modifiers=self.update_modifiers_cb.isChecked(),
            update_sub_modifiers=self.update_sub_modifiers_cb.isChecked(),
            validate_by_id=self.validation_selector.validate_by_id,
            validate_by_name=self.validation_selector.validate_by_name,
            require_both_id_and_name=self.validation_selector.require_both_id_and_name,
            use_hierarchy=self.validation_selector.use_hierarchy,
            item_price_scope=self.scope_controls.items.scope,
            modifier_price_scope=self.scope_controls.modifiers.scope,
            sub_modifier_price_scope=self.scope_controls.sub_modifiers.scope,
            reconcile_items=self.scope_controls.items.reconcile,
            reconcile_modifiers=self.scope_controls.modifiers.reconcile,
            reconcile_sub_modifiers=self.scope_controls.sub_modifiers.reconcile,
        )
