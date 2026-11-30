from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from app.services.excel.excel_import_service import ExcelImportService


class LoadSheetWorker(QObject):
    progress = Signal(int, int)
    status = Signal(str)
    finished = Signal(bool, object, object, str)

    def __init__(self, path: str):
        super().__init__()
        self._path = path
        self._importer = ExcelImportService()

    def run(self) -> None:
        try:
            self.status.emit("Reading spreadsheet...")
            summary, rows, warnings = self._importer.read(
                self._path, on_progress=lambda done, total: self.progress.emit(done, total),
            )
            self.finished.emit(True, summary, (rows, warnings), "")
        except Exception as exc:
            self.finished.emit(False, None, None, str(exc))
