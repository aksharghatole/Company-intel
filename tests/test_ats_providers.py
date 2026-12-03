import unittest
from unittest.mock import patch, Mock

from ats_providers import (parse_board_link, discover_board_links, fetch_workable,
                           fetch_recruitee, fetch_smartrecruiters)
from technographics import discover_jobs, fetch_greenhouse, fetch_lever, guess_slugs, summarize_evidence


class ProviderTests(unittest.TestCase):
    def test_board_links(self):
        self.assertEqual(parse_board_link("https://jobs.smartrecruiters.com/Acme"), ("smartrecruiters", "Acme"))
        self.assertEqual(parse_board_link("https://acme.recruitee.com/o/test"), ("recruitee", "acme"))
        self.assertIsNone(parse_board_link("https://jobs.lever.co.evil.example/acme"))
        self.assertIsNone(parse_board_link("https://apply.workable.com/j/123"))
        self.assertIsNone(parse_board_link("https://jobs.lever.co/user%2fother"))

    @patch("ats_providers.safe_request")
    def test_discovery_source(self, fetch):
        fetch.return_value = Mock(status_code=200, url="https://acme.com/careers",
                                  text='<a href="https://apply.workable.com/acme/">Jobs</a>')
        self.assertEqual(discover_board_links("acme.com"),
                         [("workable", "acme", "https://acme.com/careers")])

    @patch("ats_providers._json")
    def test_workable(self, get):
        get.return_value = {"jobs": [{"title": "Engineer", "description": "Firmware", "url": "https://example.com/j/1"}]}
        self.assertEqual(fetch_workable("acme")[0]["content"], "Firmware")
        self.assertIsNone(fetch_workable("../acme"))
        get.assert_called_once()

    @patch("ats_providers._json")
    def test_recruitee(self, get):
        get.return_value = {"offers": [{"title": "Engineer", "description": "PCB", "requirements": "CAD", "slug": "engineer"}]}
        self.assertEqual(fetch_recruitee("acme")[0]["url"], "https://acme.recruitee.com/o/engineer")
        self.assertEqual(fetch_recruitee("acme")[0]["content"], "PCB CAD")

    @patch("ats_providers._json")
    def test_smartrecruiters_details(self, get):
        get.side_effect = [{"content": [{"id": "123", "name": "Engineer"}]},
                           {"name": "Engineer", "jobAd": {"sections": {"jobDescription": {"text": "ENOVIA"}}},
                            "postingUrl": "https://jobs.smartrecruiters.com/acme/123"}]
        self.assertEqual(fetch_smartrecruiters("acme")[0]["content"], "ENOVIA")
        self.assertEqual(get.call_count, 2)

    @patch("technographics.requests.get")
    def test_greenhouse_preserves_only_source_updated_dates(self, get):
        response = Mock(status_code=200)
        response.json.return_value = {"jobs": [
            {"title": "Engineer", "content": "Firmware", "absolute_url": "https://jobs.example/1", "updated_at": "2026-11-20T10:00:00Z"},
            {"title": "Technician", "content": "Testing", "absolute_url": "https://jobs.example/2"},
        ]}
        get.return_value = response

        jobs = fetch_greenhouse("acme")

        self.assertEqual(jobs[0]["posted_at"], "2026-11-20T10:00:00Z")
        self.assertEqual(jobs[1]["posted_at"], "")

    @patch("technographics.fetch_workable", return_value=[])
    @patch("technographics.discover_board_links", return_value=[("workable", "acme", "https://acme.com/careers")])
    def test_linked_empty_board(self, discover, fetch):
        self.assertEqual(discover_jobs("Acme", "acme.com"),
                         ([], "workable:acme", "website-linked", "https://acme.com/careers"))

    def test_slugs(self):
        self.assertEqual(guess_slugs("Acme & Co.", "www.acme.com")[0], "acme")
        self.assertNotIn("www", guess_slugs("Acme", "www.acme.com"))


    def test_evidence_links_ignore_tracking_and_fragments(self):
        summary = summarize_evidence({"PLM": {"ENOVIA": [
            {"url": "https://jobs.example.com/role/123?utm_source=mail#apply"},
            {"url": "https://jobs.example.com/role/123/?ref=careers"},
            {"url": "https://jobs.example.com/role/456"},
        ]}})
        evidence = summary["PLM"]["ENOVIA"]
        self.assertEqual(evidence["distinct_job_links"], 2)
        self.assertEqual(evidence["strength"], "multiple job links")


    def test_non_web_and_malformed_urls_do_not_count_as_job_links(self):
        summary = summarize_evidence({"PLM": {"ENOVIA": [
            {"url": "https://jobs.example.com/role/123"},
            {"url": "mailto:jobs@example.com"},
            {"url": "javascript:void(0)"},
            {"url": "not a URL"},
            {"url": "https://jobs.example.com:invalid/role/456"},
            {"url": "https://user:secret@jobs.example.com/role/789"},
        ]}})

        evidence = summary["PLM"]["ENOVIA"]
        self.assertEqual(evidence["distinct_job_links"], 1)
        self.assertEqual(evidence["strength"], "single job link")




if __name__ == "__main__":
    unittest.main()



    @patch("technographics.requests.get")
    def test_lever_preserves_valid_source_creation_dates(self, get):
        response = Mock(status_code=200)
        response.json.return_value = [
            {
                "text": "Engineer",
                "descriptionPlain": "Firmware",
                "hostedUrl": "https://jobs.example/1",
                "createdAt": 1767225600000,
            },
            {
                "text": "Technician",
                "descriptionPlain": "Testing",
                "hostedUrl": "https://jobs.example/2",
                "createdAt": "unknown",
            },
            {
                "text": "Designer",
                "descriptionPlain": "CAD",
                "hostedUrl": "https://jobs.example/3",
            },
        ]
        get.return_value = response

        jobs = fetch_lever("acme")

        self.assertEqual(jobs[0]["posted_at"], "2026-01-01T00:00:00+00:00")
        self.assertEqual(jobs[1]["posted_at"], "")
        self.assertEqual(jobs[2]["posted_at"], "")
