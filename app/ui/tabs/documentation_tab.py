from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QMovie, QPixmap
from PySide6.QtWidgets import QLabel, QScrollArea, QVBoxLayout, QWidget

from app.ui.asset_loader import AssetLoader

_INTRO_HTML = """
<h2 align='center'>Grub Bulk Price Updater</h2>
<p align='center'>This tool helps you connect to Grubtech, load an edited price sheet, and push price updates back to the live menu.</p>
<p align='center'><b>Workflow:</b></p>
<ul>
<p align='center'>Connect to Grubtech using your browser</p>
<p align='center'>Fill menu ID, partner ID, and your email on the Connect page.</p>
<p align='center'>Load your edited Excel sheet from GrubCenter.</p>
<p align='center'>Review the sheet preview and push the price changes.</p>
</ul>
<p align='center' style='font-size:14px;'><b>Created by:</b> <b style='color:#F52727;'>Sayed Ehab</b></p>
<p align='center'><b>Computer Graphics Technical Director</b></p>
<p align='center'><a href='https://www.linkedin.com/in/sayedehab01/' style='color:#1a73e8;'>Visit LinkedIn</a></p>
<p align='center'><a href='https://www.github.com/sayedehab001/' style='color:#1a73e8;'>Visit GitHub</a></p>
"""

_LOGO_SIZE = (200, 59)


class DocumentationTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self) -> None:
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        outer_layout.addWidget(scroll_area)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(16, 16, 16, 16)
        content_layout.setSpacing(16)
        content_layout.setAlignment(Qt.AlignTop)

        content_layout.addWidget(self._build_intro_label())
        content_layout.addWidget(self._build_logo_label(), alignment=Qt.AlignCenter)
        content_layout.addWidget(self._build_animation_label(), alignment=Qt.AlignCenter)
        content_layout.addStretch(1)

        scroll_area.setWidget(content)

    @staticmethod
    def _build_intro_label() -> QLabel:
        label = QLabel(_INTRO_HTML)
        label.setOpenExternalLinks(True)
        label.setWordWrap(True)
        label.setAlignment(Qt.AlignCenter)
        label.setTextFormat(Qt.RichText)
        label.setTextInteractionFlags(Qt.TextBrowserInteraction)
        return label

    @staticmethod
    def _build_logo_label() -> QLabel:
        label = QLabel()
        pixmap = QPixmap(AssetLoader.path_for("grubtech_logo.png"))
        label.setFixedSize(*_LOGO_SIZE)
        label.setPixmap(pixmap.scaled(label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        label.setAlignment(Qt.AlignCenter)
        return label

    def _build_animation_label(self) -> QLabel:
        label = QLabel()
        label.setAlignment(Qt.AlignCenter)
        self._movie = QMovie(AssetLoader.path_for("loading_animation.gif"))
        label.setMovie(self._movie)
        self._movie.start()
        return label
