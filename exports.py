"""Export single-company scan reports in a spreadsheet-friendly format."""
import csv
import io
import json

from openpyxl import Workbook


def _spreadsheet_safe(value):
    """Keep spreadsheet apps from evaluating untrusted text as a formula."""
    if isinstance(value, str) and (
        value.startswith(("\\t", "\\r"))
        or value.lstrip().startswith(("=", "+", "-", "@"))
    ):
        return "'" + value
    return value


def report_to_csv_bytes(report):
    """Serialize one report row, preserving nested evidence as JSON cells."""
    row = {
        key: json.dumps(value, ensure_ascii=False, default=str)
        if isinstance(value, (dict, list))
        else _spreadsheet_safe(value)
        for key, value in report.items()
    }
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(row))
    writer.writeheader()
    writer.writerow(row)
    return output.getvalue().encode("utf-8-sig")


def report_to_excel_bytes(report):
    """Serialize one report row with nested evidence retained as JSON cells."""
    row = {
        key: json.dumps(value, ensure_ascii=False, default=str)
        if isinstance(value, (dict, list))
        else _spreadsheet_safe(value)
        for key, value in report.items()
    }
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Company Intel"
    sheet.append(list(row))
    sheet.append(list(row.values()))
    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()
