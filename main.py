import sys

from PySide6.QtWidgets import QApplication

from app.ui.main_window import MainWindow
from app.ui.theme import DARK_THEME_STYLESHEET


class Application:
    def __init__(self, argv: list[str]):
        self._qt_app = QApplication(argv)
        self._qt_app.setStyleSheet(DARK_THEME_STYLESHEET)
        self._window = MainWindow()

    def run(self) -> int:
        self._window.show()
        return self._qt_app.exec()


def main() -> None:
    sys.exit(Application(sys.argv).run())


if __name__ == "__main__":
    main()
