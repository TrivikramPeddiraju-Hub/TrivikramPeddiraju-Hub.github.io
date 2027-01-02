"""Check that the published mobile comparison and sample export match audited SQL."""
import csv
import io
import unittest
from html.parser import HTMLParser
from build_pareto_page import outputs
from denial_pareto import analyze
from quality_audit import ROOT, load_claims


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.links.append(dict(attrs))


class ParetoPageTests(unittest.TestCase):
    def setUp(self):
        self.rows = load_claims(ROOT / "claims.csv")
        self.generated = outputs(self.rows)

    def test_published_outputs_current(self):
        for path, content in self.generated.items():
            self.assertEqual((ROOT / path).read_text(), content, path)

    def test_export_and_page_agree_with_query(self):
        report = analyze(self.rows, "2026-02")
        records = list(csv.DictReader(io.StringIO(self.generated["february_pareto.csv"])))
        page = self.generated["pareto.html"]
        self.assertEqual(len(records), len(report["reasons"]))
        for record, reason in zip(records, report["reasons"]):
            self.assertEqual(record["denial_reason"], reason["denial_reason"])
            self.assertEqual(int(record["denied_billed"]), reason["denied_billed"])
            self.assertEqual(float(record["cumulative_exposure_pct"]), reason["cumulative_exposure_pct"])
            self.assertIn(reason["denial_reason"], page)
            self.assertIn(f"{reason['cumulative_exposure_pct']:.2f}% cumulative", page)
        self.assertIn("90.16%", page)
        self.assertIn("79.41%", page)

    def test_links_and_scope(self):
        parser = Links()
        parser.feed(self.generated["pareto.html"])
        self.assertTrue(any(a.get("href") == "february_pareto.csv" and "download" in a for a in parser.links))
        parser = Links()
        parser.feed((ROOT / "index.html").read_text())
        self.assertTrue(any(a.get("href") == "pareto.html" for a in parser.links))
        self.assertIn("Fixed snapshots", self.generated["pareto.html"])
        self.assertIn("has not been executed", self.generated["pareto.html"])


if __name__ == "__main__":
    unittest.main()
