import csv
import io
import json
import unittest

from openpyxl import load_workbook

from exports import report_to_csv_bytes, report_to_excel_bytes


class ReportExportTests(unittest.TestCase):
    def test_single_scan_csv_preserves_nested_evidence_and_unicode(self):
        report = {
            "company": "Café Labs",
            "domain": "example.com",
            "notes": "  =HYPERLINK(\"https://bad.example\")",
            "tabbed": "\t=cmd",
            "carriage": "\r=cmd",
            "technographics": {"PLM": {"ENOVIA": [{"url": "https://example.com/jobs/1"}]}},
        }

        content = report_to_csv_bytes(report)
        rows = list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["company"], "Café Labs")
        self.assertEqual(rows[0]["notes"], "'  =HYPERLINK(\"https://bad.example\")")
        self.assertEqual(rows[0]["tabbed"], "'\t=cmd")
        self.assertEqual(rows[0]["carriage"], "'\r=cmd")
        self.assertEqual(json.loads(rows[0]["technographics"]), report["technographics"])


    def test_single_scan_excel_preserves_evidence_and_neutralizes_formulas(self):
        report = {
            "company": "Café Labs",
            "notes": "=HYPERLINK(\"https://bad.example\")",
            "tabbed": "\t=cmd",
            "carriage": "\r=cmd",
            "technographics": {"PLM": {"ENOVIA": [{"url": "https://example.com/jobs/1"}]}},
        }

        workbook = load_workbook(io.BytesIO(report_to_excel_bytes(report)))
        sheet = workbook["Company Intel"]
        self.assertEqual(sheet["A2"].value, "Café Labs")
        self.assertEqual(sheet["B2"].value, "'=HYPERLINK(\"https://bad.example\")")
        self.assertEqual(sheet["B2"].data_type, "s")
        self.assertEqual(sheet["C2"].value, "'\t=cmd")
        self.assertEqual(sheet["C2"].data_type, "s")
        self.assertEqual(sheet["D2"].value, "'\n=cmd")  # openpyxl normalizes CR to LF
        self.assertEqual(sheet["D2"].data_type, "s")
        self.assertEqual(json.loads(sheet["E2"].value), report["technographics"])


if __name__ == "__main__":
    unittest.main()
