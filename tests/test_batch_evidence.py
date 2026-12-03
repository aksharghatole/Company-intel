import io
import json
import unittest
from unittest.mock import patch

import pandas as pd
from openpyxl import load_workbook

from batch import scan_one, scan_dataframe, results_to_csv_bytes, results_to_excel_bytes, failed_rows_to_csv_bytes, evidence_dataframe


class BatchEvidenceTests(unittest.TestCase):
    @patch("batch.get_tech_stack", return_value={"detected": []})
    @patch("batch.get_hiring_signals", return_value={})
    @patch("batch.get_firmographics", return_value={})
    @patch("batch.scan_technographics_free")
    def test_ats_evidence_export(self, ats, firm, hiring, tech):
        job = {"job_title": "Engineer", "url": "https://example.com/jobs/1", "posted_at": "2026-11-01"}
        ats.return_value = {"ats_detected": "greenhouse:acme", "jobs_scanned": 3,
                            "ats_identity": "website-linked",
                            "ats_source_url": "https://example.com/careers",
                            "from_jobs": {"PLM": {"ENOVIA": [job, job]}}}
        row = scan_one({"company": "Acme", "domain": "example.com"})
        self.assertEqual(row["plm_vendors"], "ENOVIA")
        self.assertEqual(row["ats_jobs_scanned"], 3)
        self.assertEqual(row["evidence_count"], 1)
        evidence = json.loads(row["job_evidence_json"])[0]
        self.assertEqual(evidence["url"], job["url"])
        self.assertEqual(evidence["posted_at"], "2026-11-01")
        self.assertEqual(evidence["ats_identity"], "website-linked")
        self.assertEqual(evidence["ats_review_status"], "source-linked")
        self.assertEqual(evidence["ats_detected"], "greenhouse:acme")
        self.assertEqual(evidence["ats_source_url"], "https://example.com/careers")
        self.assertEqual(evidence["qualification_status"], "source-linked")
        self.assertEqual(evidence["mention_context"], "ambiguous")
        self.assertTrue(evidence["mention_review_required"])
        book = load_workbook(io.BytesIO(results_to_excel_bytes(pd.DataFrame([row]))))
        self.assertEqual(book.sheetnames, ["Company Intel", "Job Evidence"])
        self.assertEqual(book["Job Evidence"]["F2"].value, job["url"])
        self.assertEqual(book["Job Evidence"]["J2"].value, "greenhouse:acme")
        self.assertEqual(book["Job Evidence"]["K2"].value, "website-linked")
        self.assertEqual(book["Job Evidence"]["L2"].value, "source-linked")
        self.assertEqual(book["Job Evidence"]["M2"].value, "https://example.com/careers")
        self.assertEqual(book["Job Evidence"]["O2"].value, "ambiguous")
        self.assertTrue(book["Job Evidence"]["P2"].value)
        self.assertEqual(book["Job Evidence"]["Q2"].value, "source-linked")
        self.assertEqual(book["Job Evidence"]["R2"].value, "2026-11-01")

    @patch("batch.get_tech_stack", return_value={"detected": []})
    @patch("batch.get_hiring_signals", return_value={})
    @patch("batch.get_firmographics", return_value={})
    @patch("batch.scan_technographics_free")
    def test_inferred_board_evidence_is_marked_for_review(self, ats, _firm, _hiring, _tech):
        ats.return_value = {"ats_detected": "greenhouse:acme", "ats_identity": "inferred",
                            "from_jobs": {"PLM": {"ENOVIA": [{"job_title": "Engineer", "url": "https://jobs.example/1"}]}}}
        row = scan_one({"company": "Acme", "domain": "example.com"})
        evidence = json.loads(row["job_evidence_json"])[0]
        self.assertEqual(row["plm_vendors"], "")
        self.assertEqual(row["verified_evidence_count"], 0)
        self.assertEqual(row["review_needed_evidence_count"], 1)
        self.assertEqual(evidence["qualification_status"], "review-needed")
        self.assertEqual(evidence["ats_review_status"], "review-needed")

    @patch("batch.scan_one")
    def test_input_order_and_failed_row(self, scan):
        def fake(row):
            if row["company"] == "B":
                raise RuntimeError("failed")
            return row
        scan.side_effect = fake
        df = pd.DataFrame([{"company": name, "domain": "example.com"} for name in "ABC"])
        progress = []
        result = scan_dataframe(df, max_workers=3, delay=0,
                                on_progress=lambda completed, total: progress.append((completed, total)))
        self.assertEqual(progress, [(1, 3), (2, 3), (3, 3)])
        self.assertEqual(result["company"].tolist(), ["A", "B", "C"])
        self.assertEqual(result.loc[1, "error"], "failed")

    def test_failed_rows_export_only_retryable_inputs_and_escape_formulas(self):
        df = pd.DataFrame([
            {"company": "=Acme", "domain": "acme.com", "error": "timeout", "tech_stack": "ignored"},
            {"company": "Beta", "domain": "beta.com", "error": ""},
            {"company": "Gamma", "domain": "gamma.com", "error": None},
        ])
        exported = pd.read_csv(io.BytesIO(failed_rows_to_csv_bytes(df)))
        self.assertEqual(exported.columns.tolist(), ["company", "domain", "error"])
        self.assertEqual(exported["domain"].tolist(), ["acme.com"])
        self.assertEqual(exported.loc[0, "company"], "'=Acme")

    def test_older_evidence_without_observation_timestamp_exports_blank(self):
        source = pd.DataFrame([{
            "company": "Acme",
            "domain": "acme.example",
            "job_evidence_json": json.dumps([{
                "category": "PLM",
                "vendor": "ENOVIA",
                "job_title": "PLM Engineer",
                "url": "https://jobs.example/1",
            }]),
        }])
        exported = evidence_dataframe(source)
        self.assertTrue(pd.isna(exported.loc[0, "observed_at"]))

    def test_observation_timestamp_survives_job_evidence_export(self):
        source = pd.DataFrame([{
            "company": "Acme",
            "domain": "acme.example",
            "job_evidence_json": json.dumps([{
                "category": "PLM",
                "vendor": "ENOVIA",
                "job_title": "PLM Engineer",
                "url": "https://jobs.example/1",
                "observed_at": "2026-12-02T03:00:00+00:00",
            }]),
        }])
        exported = evidence_dataframe(source)
        self.assertIn("observed_at", exported.columns)
        self.assertEqual(exported.loc[0, "observed_at"], "2026-12-02T03:00:00+00:00")

    def test_formula_safety(self):
        df = pd.DataFrame([{"company": "=1+1", "domain": "example.com"}])
        self.assertIn("'=1+1", results_to_csv_bytes(df).decode())
        workbook = load_workbook(io.BytesIO(results_to_excel_bytes(df)))
        self.assertEqual(workbook["Company Intel"]["A2"].data_type, "s")


if __name__ == "__main__":
    unittest.main()
