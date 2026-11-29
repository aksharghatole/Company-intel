"""Export single-company scan reports in a spreadsheet-friendly format."""
import csv
import io
import json


def _spreadsheet_safe(value):
    """Keep spreadsheet apps from evaluating untrusted text as a formula."""
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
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
