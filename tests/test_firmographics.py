import unittest
from unittest.mock import Mock, patch

from intel import get_firmographics


class FirmographicsTests(unittest.TestCase):
    @patch("intel._fetch")
    def test_searches_later_pages_for_revenue_after_finding_employees(self, fetch):
        fetch.side_effect = [
            Mock(text="<p>2,000 employees</p>"),
            Mock(text="<p>About our company</p>"),
            Mock(text="<p>Revenue: $5 billion</p>"),
        ]

        result = get_firmographics("Acme", "acme.example")

        self.assertEqual(result["employees_mentioned"], "2,000 employees")
        self.assertEqual(result["revenue_mentioned"], "Revenue: $5 billion")
        self.assertEqual(
            [call.args[0] for call in fetch.call_args_list],
            [
                "https://acme.example",
                "https://acme.example/about",
                "https://acme.example/about-us",
            ],
        )


if __name__ == "__main__":
    unittest.main()
