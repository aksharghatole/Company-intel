import unittest
from unittest.mock import patch

from technographics import scan_jobs_for_tech, scan_technographics_free, summarize_evidence


def job(content, url="https://example.com/jobs/1", title="Engineer"):
    return {"title": title, "content": content, "url": url}


class EngineeringSignalsTests(unittest.TestCase):
    def test_aliases_and_html(self):
        result = scan_jobs_for_tech([job("Dassault <b>3DX</b> and ENOVIA; PCB&nbsp;layout; FreeRTOS")])
        self.assertIn("3DEXPERIENCE", result["PLM"])
        self.assertIn("ENOVIA", result["PLM"])
        self.assertIn("PCB design", result["Embedded"])
        self.assertIn("FreeRTOS", result["Embedded"])
        self.assertEqual(result["PLM"]["3DEXPERIENCE"][0]["matched_term"], "3DX")
        self.assertNotIn("<b>", result["PLM"]["3DEXPERIENCE"][0]["snippet"])

    def test_ambiguous_terms_not_matches(self):
        result = scan_jobs_for_tech([job("A typical workday; an inventor; watch Plex; 3DX")])
        self.assertEqual(result, {})

    def test_later_valid_context(self):
        result = scan_jobs_for_tech([job("3DX " + "x " * 100 + " PLM platform 3DX")])
        self.assertIn("3DEXPERIENCE", result["PLM"])

    def test_mention_context_is_conservative_and_reviewable(self):
        cases = [
            ("You will administer ENOVIA and maintain product workflows.", "direct_role_responsibility", False),
            ("ENOVIA experience is required for this role.", "required_skill", True),
            ("Experience with ENOVIA is preferred.", "preferred_skill", True),
            ("Our customer project uses ENOVIA for product data.", "customer_or_consulting_project", True),
            ("We are migrating from ENOVIA to a new PLM.", "historical_or_migration", True),
            ("Exposure to ENOVIA.", "ambiguous", True),
            ("Responsible for customer onboarding. ENOVIA exposure.", "ambiguous", True),
            ("We migrated from CATIA years ago. ENOVIA experience is required.", "required_skill", True),
        ]
        for content, expected_context, expected_review in cases:
            with self.subTest(content=content):
                evidence = scan_jobs_for_tech([job(content)])["PLM"]["ENOVIA"][0]
                self.assertEqual(evidence["mention_context"], expected_context)
                self.assertEqual(evidence["mention_review_required"], expected_review)

    def test_corroboration_preserves_posting_ids_but_drops_tracking_parameters(self):
        result = scan_jobs_for_tech([
            job("Firmware", "https://jobs.example/role?job=1&utm_source=mail#apply"),
            job("Firmware", "https://JOBS.example:443/role?utm_campaign=weekly&job=1"),
            job("Firmware", "https://jobs.example/role?job=2"),
        ])
        strength = summarize_evidence(result)["Embedded"]["Firmware"]
        self.assertEqual(strength["distinct_job_links"], 2)
        self.assertEqual(strength["strength"], "multiple job links")

    @patch("technographics._discover_jobs")
    def test_inferred_board_mentions_are_quarantined(self, discover):
        discover.return_value = (
            [job("You will administer ENOVIA and maintain product workflows.")],
            "greenhouse:acme", "inferred", "", {"ats_access": "available"},
        )
        result = scan_technographics_free("Acme", "example.com")
        self.assertEqual(result["from_jobs"], {})
        self.assertEqual(result["evidence_summary"], {})
        self.assertIn("ENOVIA", result["review_needed_from_jobs"]["PLM"])
        self.assertEqual(
            result["review_needed_evidence_summary"]["PLM"]["ENOVIA"]["distinct_job_links"],
            1,
        )

    def test_posting_date_is_preserved_without_inventing_missing_dates(self):
        dated = {**job("ENOVIA experience is required."), "posted_date": "2026-11-01"}
        unknown = job("ENOVIA experience is required.", url="https://example.com/jobs/2")
        result = scan_jobs_for_tech([dated, unknown])["PLM"]["ENOVIA"]
        self.assertEqual([item["posted_at"] for item in result], ["2026-11-01", ""])

    def test_null_content(self):
        self.assertEqual(scan_jobs_for_tech([{"title": None, "content": None}]), {})

    def test_corroboration_deduplicates_job_links(self):
        result = scan_jobs_for_tech([job("Firmware"), job("Firmware"), job("Firmware", "https://example.com/jobs/2")])
        strength = summarize_evidence(result)["Embedded"]["Firmware"]
        self.assertEqual(strength["distinct_job_links"], 2)
        self.assertEqual(strength["strength"], "multiple job links")


if __name__ == "__main__":
    unittest.main()
