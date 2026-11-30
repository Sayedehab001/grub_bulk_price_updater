from __future__ import annotations


class Palette:
    BACKGROUND = "#000000"
    SURFACE = "#000000"
    SURFACE_RAISED = "#000000"
    BORDER = "#000000"
    BORDER_FOCUS = "#000000"
    QSpliter_HANDLE = "#6bc2ad"
    QScrollBar_HANDLE = "#6bc2ad"
    TEXT_PRIMARY = "#f0f3f6"
    TEXT_SECONDARY = "#9aa7b5"
    TEXT_DISABLED = "#5c6773"


    white = "#ffffff"

    ACCENT = "#58a492"
    ACCENT_HOVER = "#6bc2ad"
    ACCENT_PRESSED = "#3f7d70"

    SUCCESS = "#3fb950"
    SUCCESS_HOVER = "#56d364"
    SUCCESS_PRESSED = "#2c8a39"

    DANGER = "#f85149"
    DANGER_HOVER = "#ff6a62"
    DANGER_PRESSED = "#c9362f"

    INFO = "#4c9eea"
    INFO_HOVER = "#6bb0ef"
    INFO_PRESSED = "#3579c4"

    EDITABLE_HIGHLIGHT = "#2f5233"


class ButtonRole:
    PRIMARY = "primary"
    SUCCESS = "success"
    DANGER = "danger"
    INFO = "info"


def _button_variant_qss(class_name: str, base: str, hover: str, pressed: str) -> str:
    return f"""
QPushButton[class="{class_name}"] {{
    background-color: {base};
    color: #ffffff;
    border: 1px solid {base};
}}
QPushButton[class="{class_name}"]:hover {{
    background-color: {hover};
    border-color: {hover};
}}
QPushButton[class="{class_name}"]:pressed {{
    background-color: {pressed};
    border-color: {pressed};
}}
QPushButton[class="{class_name}"]:disabled {{
    background-color: {Palette.SURFACE_RAISED};
    color: {Palette.TEXT_DISABLED};
    border-color: {Palette.BORDER};
}}
"""


DARK_THEME_STYLESHEET = f"""
QMainWindow {{
    background-color: {Palette.BACKGROUND};
}}

QWidget {{
    background-color: transparent;
    color: {Palette.TEXT_PRIMARY};
    font-family: "Segoe UI", "Arial", sans-serif;
    font-size: 13px;
}}

QLabel {{
    color: {Palette.TEXT_PRIMARY};
}}

QLabel#statusLabel {{
    color: {Palette.TEXT_SECONDARY};
    font-style: italic;
}}

QLabel#sectionCaption {{
    color: {Palette.TEXT_SECONDARY};
    font-size: 12px;
}}

QTabWidget::pane {{
    border: 1px solid {Palette.BORDER};
    border-radius: 8px;
    background-color: {Palette.BACKGROUND};
    top: -1px;
}}

QTabBar::tab {{
    background-color: {Palette.SURFACE};
    color: {Palette.TEXT_SECONDARY};
    border: 1px solid {Palette.BORDER};
    border-bottom: none;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    padding: 9px 20px;
    margin-right: 2px;
}}

QTabBar::tab:selected {{
    background-color: {Palette.BACKGROUND};
    color: {Palette.TEXT_PRIMARY};
    border-bottom: 2px solid {Palette.ACCENT};
    font-weight: 600;
}}

QTabBar::tab:hover:!selected {{
    color: {Palette.TEXT_PRIMARY};
    background-color: {Palette.SURFACE_RAISED};
}}

QGroupBox {{
    background-color: {Palette.SURFACE};
    border: 1px solid {Palette.BORDER};
    border-radius: 10px;
    margin-top: 14px;
    padding: 14px 12px 12px 12px;
    font-weight: 600;
}}

QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 6px;
    color: {Palette.ACCENT};
}}

QLineEdit, QComboBox, QSpinBox {{
    background-color: {Palette.SURFACE_RAISED};
    color: {Palette.TEXT_PRIMARY};
    border: 1px solid {Palette.BORDER};
    border-radius: 6px;
    padding: 6px 8px;
    selection-background-color: {Palette.ACCENT};
}}

QLineEdit:focus, QComboBox:focus {{
    border: 1px solid {Palette.BORDER_FOCUS};
}}

QLineEdit:disabled, QComboBox:disabled {{
    color: {Palette.TEXT_DISABLED};
}}

QComboBox::drop-down {{
    border: none;
    width: 22px;
}}

QComboBox QAbstractItemView {{
    background-color: {Palette.SURFACE_RAISED};
    color: {Palette.TEXT_PRIMARY};
    border: 1px solid {Palette.BORDER};
    selection-background-color: {Palette.ACCENT};
    outline: none;
}}

QPushButton {{
    background-color: {Palette.SURFACE_RAISED};
    color: {Palette.TEXT_PRIMARY};
    border: 1px solid {Palette.BORDER};
    border-radius: 6px;
    padding: 7px 16px;
    font-weight: 600;
}}

QPushButton:hover {{
    border-color: {Palette.ACCENT};
}}

QPushButton:disabled {{
    color: {Palette.TEXT_DISABLED};
}}

{_button_variant_qss(ButtonRole.PRIMARY, Palette.ACCENT, Palette.ACCENT_HOVER, Palette.ACCENT_PRESSED)}
{_button_variant_qss(ButtonRole.SUCCESS, Palette.SUCCESS, Palette.SUCCESS_HOVER, Palette.SUCCESS_PRESSED)}
{_button_variant_qss(ButtonRole.DANGER, Palette.DANGER, Palette.DANGER_HOVER, Palette.DANGER_PRESSED)}
{_button_variant_qss(ButtonRole.INFO, Palette.INFO, Palette.INFO_HOVER, Palette.INFO_PRESSED)}

QCheckBox, QRadioButton {{
    color: {Palette.TEXT_PRIMARY};
    spacing: 8px;
}}

QCheckBox::indicator, QRadioButton::indicator {{
    width: 15px;
    height: 15px;
    border: 1px solid {Palette.white};
    background-color: {Palette.SURFACE_RAISED};
}}

QCheckBox::indicator {{
    border-radius: 4px;
}}

QRadioButton::indicator {{
    border-radius: 8px;
}}

QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
    background-color: {Palette.ACCENT};
    border-color: {Palette.ACCENT};
}}

QCheckBox::indicator:disabled, QRadioButton::indicator:disabled {{
    border-color: {Palette.white};
}}

QProgressBar {{
    background-color: {Palette.SURFACE_RAISED};
    border: 1px solid {Palette.BORDER};
    border-radius: 6px;
    text-align: center;
    color: {Palette.TEXT_PRIMARY};
    height: 16px;
}}

QProgressBar::chunk {{
    background-color: {Palette.ACCENT};
    border-radius: 5px;
}}

QTextEdit {{
    background-color: {Palette.SURFACE};
    color: {Palette.TEXT_PRIMARY};
    border: 1px solid {Palette.BORDER};
    border-radius: 6px;
    padding: 6px;
}}

QTableWidget {{
    background-color: {Palette.SURFACE};
    alternate-background-color: {Palette.SURFACE_RAISED};
    color: {Palette.TEXT_PRIMARY};
    border: 1px solid {Palette.BORDER};
    border-radius: 6px;
    gridline-color: {Palette.BORDER};
}}

QTableWidget::item:selected {{
    background-color: {Palette.ACCENT_PRESSED};
}}

QHeaderView::section {{
    background-color: {Palette.SURFACE_RAISED};
    color: {Palette.TEXT_PRIMARY};
    border: none;
    border-bottom: 2px solid {Palette.ACCENT};
    border-right: 1px solid {Palette.BORDER};
    padding: 6px;
    font-weight: 600;
}}

QSplitter::handle {{
    background-color: {Palette.QSpliter_HANDLE};
}}

QSplitter::handle:horizontal {{
    width: 2px;
}}

QSplitter::handle:vertical {{
    height: 2px;
}}
QSplitter::handle:horizontal:hover {{
    background-color: {Palette.ACCENT_HOVER};
}}
QSplitter::handle:vertical:hover {{
    background-color: {Palette.ACCENT_HOVER};
}}
QScrollArea {{
    border: none;
}}

QMenu {{
    background-color: {Palette.SURFACE_RAISED};
    color: {Palette.TEXT_PRIMARY};
    border: 1px solid {Palette.BORDER};
}}

QMenu::item:selected {{
    background-color: {Palette.ACCENT_PRESSED};
}}

QScrollBar:horizontal {{
    max-height: 10px;
    border: none;
    margin: 0 20px 0 20px;
    background: transparent;
}}

QScrollBar:vertical {{
    max-width: 10px;
    border: none;
    margin: 20px 0 20px 0;
    background: transparent;
}}

QScrollBar::handle:horizontal, QScrollBar::handle:vertical {{
    background: {Palette.QScrollBar_HANDLE};
    border-radius: 4px;
}}

QScrollBar::handle:horizontal:hover, QScrollBar::handle:vertical:hover {{
    background: {Palette.QScrollBar_HANDLE};
}}

QScrollBar::add-line, QScrollBar::sub-line {{
    background: transparent;
    border: none;
    width: 0;
    height: 0;
}}

QScrollBar::add-page, QScrollBar::sub-page {{
    background: none;
}}

"""
