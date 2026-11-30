from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Optional

from openpyxl import load_workbook

from app.config import SheetConfig
from app.models.menu_models import MenuSummary
from app.utils.price_parser import PriceParser


@dataclass
class SheetRow:
    row_number: int
    category_id: str
    item_id: str
    item_price_major: Optional[float]
    modifier_group_id: Optional[str]
    modifier_id: Optional[str]
    modifier_price_major: Optional[float]
    sub_modifier_group_id: Optional[str]
    sub_modifier_id: Optional[str]
    sub_modifier_price_major: Optional[float]
    category_name: Optional[str] = None
    item_name: Optional[str] = None
    modifier_group_name: Optional[str] = None
    modifier_name: Optional[str] = None
    sub_modifier_group_name: Optional[str] = None
    sub_modifier_name: Optional[str] = None


class SheetColumnIndex:
    REQUIRED_COLUMNS = ("Menu Item ID", "Menu Item Price")

    def __init__(self, header_row: list):
        self._header_row = header_row
        normalized_positions = {
            self._normalize(value): position for position, value in enumerate(header_row) if value
        }
        self._column_positions: dict[str, int] = {}
        for expected_column in SheetConfig.COLUMNS:
            position = normalized_positions.get(self._normalize(expected_column))
            if position is not None:
                self._column_positions[expected_column] = position

    @staticmethod
    def _normalize(text) -> str:
        return " ".join(str(text).strip().split()).casefold()

    def missing_required_columns(self) -> list[str]:
        return [column for column in self.REQUIRED_COLUMNS if column not in self._column_positions]

    def describe_found_columns(self) -> str:
        return ", ".join(repr(value) for value in self._header_row if value) or "(no header row found)"

    def value_from(self, row_values, column_name: str):
        position = self._column_positions.get(column_name)
        if position is None or position >= len(row_values):
            return None
        return row_values[position]


class ExcelImportService:
    def read(self, path: str,
             on_progress: Optional[Callable[[int, int], None]] = None) -> tuple[MenuSummary, list[SheetRow], list[str]]:
        workbook = load_workbook(path, data_only=True)
        worksheet = workbook["Restaurant"] if "Restaurant" in workbook.sheetnames else workbook.active

        summary = self._read_summary(worksheet)
        column_index = SheetColumnIndex([cell.value for cell in worksheet[SheetConfig.DATA_START_ROW - 1]])

        missing_required = column_index.missing_required_columns()
        if missing_required:
            raise ValueError(
                f"Couldn't find required column(s) {missing_required} in row "
                f"{SheetConfig.DATA_START_ROW - 1} of the sheet. "
                f"Columns found: {column_index.describe_found_columns()}"
            )

        return summary, *self._read_rows(worksheet, column_index, on_progress)

    @staticmethod
    def _read_summary(worksheet) -> MenuSummary:
        meta_values = [cell.value for cell in worksheet[2]]
        return MenuSummary(
            menu_id=str(meta_values[1] or "") if len(meta_values) > 1 else "",
            menu_name=str(meta_values[0] or "") if len(meta_values) > 0 else "",
            currency_code=str(meta_values[2] or "") if len(meta_values) > 2 else "",
        )

    def _read_rows(self, worksheet, column_index: SheetColumnIndex,
                   on_progress: Optional[Callable[[int, int], None]]) -> tuple[list[SheetRow], list[str]]:
        warnings: list[str] = []
        rows: list[SheetRow] = []
        total_rows = worksheet.max_row - SheetConfig.DATA_START_ROW + 1 if worksheet.max_row else 0

        for position, row_values in enumerate(
            worksheet.iter_rows(min_row=SheetConfig.DATA_START_ROW, values_only=True), start=1
        ):
            excel_row_number = SheetConfig.DATA_START_ROW + position - 1
            item_id = column_index.value_from(row_values, "Menu Item ID")
            if not item_id:
                self._report_progress(on_progress, position, total_rows, every=200)
                continue

            row, row_warnings = self._build_sheet_row(excel_row_number, item_id, row_values, column_index)
            warnings.extend(row_warnings)
            rows.append(row)

            self._report_progress(on_progress, position, total_rows, every=200)

        if on_progress:
            on_progress(total_rows, total_rows)

        return rows, warnings

    def _build_sheet_row(self, excel_row_number: int, item_id, row_values, column_index: SheetColumnIndex
                          ) -> tuple[SheetRow, list[str]]:
        warnings: list[str] = []
        get = lambda column_name: column_index.value_from(row_values, column_name)

        item_price = PriceParser.parse(get("Menu Item Price"))
        if not item_price.is_valid:
            warnings.append(f"Row {excel_row_number}: unreadable Menu Item Price for item {item_id} -- skipped.")

        modifier_price = PriceParser.parse(get("Modifier Price"))
        if not modifier_price.is_valid and get("Modifier ID"):
            warnings.append(f"Row {excel_row_number}: unreadable Modifier Price -- skipped.")

        sub_modifier_price = PriceParser.parse(get("Sub-Modifier Price"))
        if not sub_modifier_price.is_valid and get("Sub-Modifier ID"):
            warnings.append(f"Row {excel_row_number}: unreadable Sub-Modifier Price -- skipped.")

        row = SheetRow(
            row_number=excel_row_number,
            category_id=str(get("Category ID") or ""),
            item_id=str(item_id),
            item_price_major=item_price.value,
            modifier_group_id=PriceParser.blank_to_none(get("Modifier Group ID")),
            modifier_id=PriceParser.blank_to_none(get("Modifier ID")),
            modifier_price_major=modifier_price.value,
            sub_modifier_group_id=PriceParser.blank_to_none(get("Sub-Modifier Group ID")),
            sub_modifier_id=PriceParser.blank_to_none(get("Sub-Modifier ID")),
            sub_modifier_price_major=sub_modifier_price.value,
            category_name=PriceParser.blank_to_none(get("Category Name")),
            item_name=PriceParser.blank_to_none(get("Menu Item Name")),
            modifier_group_name=PriceParser.blank_to_none(get("Modifier Group Name")),
            modifier_name=PriceParser.blank_to_none(get("Modifier Name")),
            sub_modifier_group_name=PriceParser.blank_to_none(get("Sub-Modifier Group Name")),
            sub_modifier_name=PriceParser.blank_to_none(get("Sub-Modifier Name")),
        )
        return row, warnings

    @staticmethod
    def _report_progress(on_progress: Optional[Callable[[int, int], None]], position: int, total: int, every: int) -> None:
        if on_progress and position % every == 0:
            on_progress(position, total)
