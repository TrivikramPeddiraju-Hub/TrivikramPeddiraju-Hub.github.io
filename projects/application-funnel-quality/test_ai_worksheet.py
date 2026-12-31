import unittest
from html.parser import HTMLParser
from run_analysis import load_events, ROOT
from receipt_reconciliation import load_receipts
from build_ai_worksheet import exercise, render


class WorksheetTests(unittest.TestCase):
    def setUp(self):
        self.data = exercise(load_events(), load_receipts())

    def test_same_fixture_and_exact_answer(self):
        a = self.data["prompt_a"].split("\n\n", 1)[0]
        b = self.data["prompt_b"].split("\n\n", 1)[0]
        self.assertEqual(a, b)
        self.assertEqual(a, "Client submit journeys: C01, C02, C03.\nServer receipt journeys: C01, C03, C04.")
        self.assertEqual((self.data["client_count"], self.data["server_count"]), (3, 3))
        self.assertEqual(self.data["matched"], ["C01", "C03"])
        self.assertEqual(self.data["client_only"], ["C02"])
        self.assertEqual(self.data["server_only"], ["C04"])

    def test_generated_page_and_reconciliation_link(self):
        html = (ROOT / "ai-summary-check.html").read_text(encoding="utf-8")
        self.assertEqual(html, render(self.data))
        self.assertIn('<details><summary>Reveal SQL-backed answer key', html)
        self.assertEqual(html.count('type="checkbox"'), 8)
        self.assertIn('href="./#receipt-check"', html)
        self.assertIn('href="receipt_reconciliation.sql"', html)
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="ai-summary-check.html"', page)


if __name__ == "__main__":
    unittest.main()
