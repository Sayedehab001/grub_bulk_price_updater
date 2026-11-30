from __future__ import annotations

from typing import Callable, Optional

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from app.config import SheetConfig
from app.models.menu_models import MenuSummary
from app.models.price_models import PriceRow


class ExcelStyleSheet:
    HEADER_FONT = Font(name="Arial", bold=True, color="FFFFFF")
    HEADER_FILL = PatternFill("solid", fgColor="2F5233")
    META_FONT = Font(name="Arial", bold=True)
    BODY_FONT = Font(name="Arial")
    EDITABLE_FILL = PatternFill("solid", fgColor="FFF9C4")


class ExcelExportService:
    def export(self, summary: MenuSummary, rows: list[PriceRow], out_path: str,
               on_progress: Optional[Callable[[int, int], None]] = None) -> str:
        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Restaurant"

        self._write_meta_header(worksheet, summary)
        header_row_index = self._write_column_header(worksheet)
        price_column_indexes = self._editable_price_column_indexes()
        self._write_rows(worksheet, rows, price_column_indexes, on_progress)
        self._apply_layout(worksheet, header_row_index)

        workbook.save(out_path)
        return out_path

    @staticmethod
    def _write_meta_header(worksheet, summary: MenuSummary) -> None:
        worksheet.append(SheetConfig.META_HEADER)
        worksheet.append([summary.menu_name, summary.menu_id, summary.currency_code])
        for row in worksheet[1:2]:
            for cell in row:
                cell.font = ExcelStyleSheet.META_FONT

    @staticmethod
    def _write_column_header(worksheet) -> int:
        header_row_index = 3
        worksheet.append(SheetConfig.COLUMNS)
        for cell in worksheet[header_row_index]:
            cell.font = ExcelStyleSheet.HEADER_FONT
            cell.fill = ExcelStyleSheet.HEADER_FILL
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        return header_row_index

    @staticmethod
    def _editable_price_column_indexes() -> dict[str, int]:
        return {
            name: index + 1 for index, name in enumerate(SheetConfig.COLUMNS)
            if name in SheetConfig.EDITABLE_PRICE_COLUMNS
        }

    @staticmethod
    def _write_rows(worksheet, rows: list[PriceRow], price_column_indexes: dict[str, int],
                     on_progress: Optional[Callable[[int, int], None]]) -> None:
        total = len(rows)
        for position, row in enumerate(rows, start=1):
            worksheet.append(row.as_row())
            excel_row_index = worksheet.max_row

            for column_index in price_column_indexes.values():
                cell = worksheet.cell(row=excel_row_index, column=column_index)
                cell.fill = ExcelStyleSheet.EDITABLE_FILL
                cell.number_format = "0.00"

            for cell in worksheet[excel_row_index]:
                if cell.font is None or cell.font.name != "Arial":
                    cell.font = ExcelStyleSheet.BODY_FONT

            if on_progress:
                on_progress(position, total)

    @staticmethod
    def _apply_layout(worksheet, header_row_index: int) -> None:
        worksheet.freeze_panes = f"A{header_row_index + 1}"
        for index, name in enumerate(SheetConfig.COLUMNS, start=1):
            width = 22 if ("Name" in name or "Description" in name) else 16
            worksheet.column_dimensions[get_column_letter(index)].width = width
