import csv
import io
import json
import unittest

from exports import report_to_csv_bytes


class ReportExportTests(unittest.TestCase):
    def test_single_scan_csv_preserves_nested_evidence_and_unicode(self):
        report = {
            "company": "Café Labs",
            "domain": "example.com",
            "notes": "  =HYPERLINK(\"https://bad.example\")",
            "technographics": {"PLM": {"ENOVIA": [{"url": "https://example.com/jobs/1"}]}},
        }

        content = report_to_csv_bytes(report)
        rows = list(csv.DictReader(io.StringIO(content.decode("utf-8-sig"))))

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["company"], "Café Labs")
        self.assertEqual(rows[0]["notes"], "'  =HYPERLINK(\"https://bad.example\")")
        self.assertEqual(json.loads(rows[0]["technographics"]), report["technographics"])


if __name__ == "__main__":
    unittest.main()
