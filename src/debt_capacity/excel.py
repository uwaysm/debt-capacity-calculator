"""Downloadable, formatted Excel snapshot."""

from io import BytesIO
from math import isinf

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from .report import Report

AUD = '"A$"#,##0.00;[Red]("A$"#,##0.00)'
PERCENT = "0.00%"
RATIO = '0.00"x";[Red](0.00"x")'


def append(sheet: Worksheet, values: tuple, formats: tuple = ()) -> None:
    """Write literal text even when a user-supplied name starts with '='."""
    sheet.append(values)
    for cell, fmt in zip(sheet[sheet.max_row], formats):
        if isinstance(cell.value, float) and isinf(cell.value):
            cell.value = "Unlimited" if fmt == AUD else "N/A"
        if isinstance(cell.value, str):
            cell.data_type = "s"
        cell.number_format = fmt


def workbook(report: Report) -> bytes:
    """Create six worksheets with numeric amounts, percentages and ratios."""
    book = Workbook()
    book.remove(book.active)
    c = report.case
    summary = book.create_sheet("Summary")
    summary.append(["Measure", "Value"])
    for key, value, fmt in [
        ("Business", c.name, "General"),
        ("Debt capacity", report.debt, AUD),
        ("Binding constraint", report.binding, "General"),
        ("Equity required", report.equity, AUD),
        ("Minimum DSCR", report.min_dscr, RATIO),
    ]:
        append(summary, (key, value), ("General", fmt))

    inputs = book.create_sheet("Assumptions")
    inputs.append(["Input", "Value"])
    for key, value, fmt in [
        ("Adjusted EBITDA", c.ebitda, AUD),
        ("Cash taxes", c.cash_taxes, AUD),
        ("Maintenance capex", c.maintenance_capex, AUD),
        ("Working capital cash flow", c.working_capital, AUD),
        ("Enterprise value", c.enterprise_value, AUD),
        ("Fees", c.fees, AUD),
        ("Rate", c.rate, PERCENT),
        ("Term (years)", c.term, "0"),
        ("Repayment", c.repayment, "General"),
        ("Interest-only years", c.interest_only_years, "0"),
        ("Max leverage", c.max_leverage, RATIO),
        ("Min DSCR", c.min_dscr, RATIO),
        ("Min ICR", c.min_icr, RATIO),
        ("Rate increase", c.stress_rate, PERCENT),
    ]:
        append(inputs, (key, value), ("General", fmt))
    for i, shock in enumerate(c.stress_ebitda, 1):
        append(inputs, (f"EBITDA shock {i}", shock), ("General", PERCENT))
    for year in range(1, c.term + 1):
        append(inputs, (f"Year {year} EBITDA", c.earnings(year)), ("General", AUD))

    limits = book.create_sheet("Capacity by constraint")
    limits.append(["Constraint", "Capacity"])
    for item in report.limits.items():
        append(limits, item, ("General", AUD))

    for title, table in [
        ("Repayment schedule", report.schedule),
        ("Covenant headroom", report.covenants),
        ("Stress tests", report.stress),
    ]:
        sheet = book.create_sheet(title)
        sheet.append(list(table.columns))
        formats = tuple(
            "General"
            if k in ("Year", "Scenario", "Breaches")
            else AUD
            if table is report.schedule or k in ("EBITDA", "CFADS")
            else RATIO
            for k in table.columns
        )
        for row in table.itertuples(index=False, name=None):
            append(sheet, row, formats)
    for sheet in book:
        sheet.freeze_panes = "B2"
        sheet.auto_filter.ref = sheet.dimensions
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="123D45")
        for i, column in enumerate(sheet.columns, 1):
            width = max(len(str(cell.value)) for cell in column)
            sheet.column_dimensions[get_column_letter(i)].width = max(20, width + 4)
    output = BytesIO()
    book.save(output)
    return output.getvalue()
