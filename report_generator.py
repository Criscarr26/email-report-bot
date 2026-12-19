"""Write the categorized messages to an Excel workbook."""
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.properties import PageSetupProperties

HEADERS = ["Sender", "Subject", "Date", "Body (first 500 characters)", "Source"]
WIDTHS = [30, 42, 19, 60, 12]
BODY_LIMIT = 500

HEADER_FILL = PatternFill("solid", start_color="366092")
TOTAL_FILL = PatternFill("solid", start_color="D9E1F2")
HEADER_FONT = Font(bold=True, color="FFFFFF")
BORDER = Border(*[Side(style="thin")] * 4)


def write_text(cell, value):
    """Store text as text: a subject such as =HYPERLINK(...) must never run as a formula."""
    cell.value = ILLEGAL_CHARACTERS_RE.sub("", value)
    cell.data_type = "s"


class ReportGenerator:
    """Create `email_report_<timestamp>.xlsx` with a summary and one sheet per category."""

    def __init__(self, output_dir=Path("reports")):
        self.output_dir = Path(output_dir)

    def generate_report(self, groups, now=None):
        now = now or datetime.now()
        workbook = Workbook()
        self._summary(workbook.active, groups, now)
        for category, messages in groups.items():
            if messages:
                self._category(workbook.create_sheet(category[:31]), messages)
        for sheet in workbook:  # print every column on one landscape page
            sheet.page_setup.orientation = "landscape"
            sheet.page_setup.fitToHeight = 0
            sheet.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        path = self.output_dir / f"email_report_{now:%Y%m%d_%H%M%S}.xlsx"
        workbook.save(path)
        return path

    @staticmethod
    def _header(sheet, row, titles):
        for column, title in enumerate(titles, 1):
            cell = sheet.cell(row, column, title)
            cell.fill, cell.font, cell.border = HEADER_FILL, HEADER_FONT, BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    def _category(self, sheet, messages):
        self._header(sheet, 1, HEADERS)
        for row, message in enumerate(messages, 2):
            date = message.date.strftime("%Y-%m-%d %H:%M:%S") if message.date else "N/A"
            values = [message.sender, message.subject, date, message.body[:BODY_LIMIT], message.source.upper()]
            for column, value in enumerate(values, 1):
                cell = sheet.cell(row, column)
                write_text(cell, value)
                cell.border = BORDER
                cell.alignment = Alignment(vertical="top", wrap_text=True)
        for column, width in enumerate(WIDTHS, 1):
            sheet.column_dimensions[get_column_letter(column)].width = width
        sheet.row_dimensions[1].height = 25
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions

    def _summary(self, sheet, groups, now):
        sheet.title = "Summary"
        sheet["A1"], sheet["A1"].font = "EMAIL SUMMARY", Font(bold=True, size=16)
        sheet["A2"] = f"Generated: {now:%Y-%m-%d %H:%M:%S}"
        self._header(sheet, 4, ["Category", "Messages", "Sources"])
        row = 5
        for category, messages in groups.items():
            sources = ", ".join(sorted({message.source for message in messages}))
            for column, value in enumerate([category, len(messages), sources], 1):
                sheet.cell(row, column, value).border = BORDER
            row += 1
        for column, value in enumerate(["TOTAL", f"=SUM(B5:B{row - 1})" if groups else 0, None], 1):
            cell = sheet.cell(row, column, value)
            cell.fill, cell.font, cell.border = TOTAL_FILL, Font(bold=True), BORDER
        for column, width in zip("ABC", (25, 14, 30)):
            sheet.column_dimensions[column].width = width
