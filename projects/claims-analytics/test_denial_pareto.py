"""Regression tests for cutoff, ties, filters and the quality gate."""
import csv
import io
import unittest
from denial_pareto import analyze, write_csv
from quality_audit import ROOT, dirty_fixture, load_claims


def fixture(amounts):
    return [dict(claim_id=f"T{i}", service_date="2026-01-01", payer="Test",
                 service_type="Lab", billed_amount=str(value), paid_amount="0",
                 status="Denied", denial_reason=reason)
            for i, (reason, value) in enumerate(amounts, 1)]


class ParetoTests(unittest.TestCase):
    def setUp(self):
        self.rows = load_claims(ROOT / "claims.csv")

    def test_baseline_rank_and_cutoff(self):
        out = analyze(self.rows)
        self.assertEqual((out["denied_claims"], out["denied_billed"]), (24, 8015))
        reasons = out["reasons"]
        self.assertEqual([r["denied_billed"] for r in reasons], [2620, 2055, 1690, 1650])
        self.assertEqual([r["cumulative_exposure_pct"] for r in reasons],
                         [32.69, 58.33, 79.41, 100.0])
        self.assertEqual(out["priority_reasons"], 4)
        self.assertEqual(reasons[0]["denial_reason"], "Duplicate submission")
        self.assertEqual(reasons[1]["denied_claims"], 7)

    def test_filter_recomputes_denominator(self):
        out = analyze(self.rows, "2026-03", "Commercial")
        self.assertEqual((out["denied_claims"], out["denied_billed"]), (3, 625))
        self.assertEqual([r["cumulative_exposure_pct"] for r in out["reasons"]],
                         [59.2, 100.0])
        self.assertEqual([r["total_denied_billed"] for r in out["reasons"]], [625, 625])

    def test_csv_export_fixed_cohort(self):
        buf = io.StringIO()
        write_csv(analyze(self.rows, "2026-02"), buf)
        parsed = list(csv.DictReader(io.StringIO(buf.getvalue())))
        self.assertEqual(len(parsed), 4)
        self.assertTrue(all(r["service_month_filter"] == "2026-02" and
                            r["payer_filter"] == "All" for r in parsed))
        self.assertEqual(sum(int(r["denied_billed"]) for r in parsed), 2745)
        self.assertEqual(parsed[-1]["investigate_first"], "0")
        self.assertEqual(parsed[-1]["cumulative_exposure_pct"], "100.0")

    def test_empty_cohort(self):
        out = analyze(self.rows, "2026-04")
        self.assertEqual(out["reasons"], [])
        self.assertEqual(out["priority_billed"], 0)
        self.assertEqual(out["denied_claims"], 0)

    def test_exact_boundary_excludes_next(self):
        out = analyze(fixture([("A", 80), ("B", 20)]))
        self.assertEqual([r["investigate_first"] for r in out["reasons"]], [1, 0])
        self.assertEqual(out["priority_billed"], 80)

    def test_ties_cross_boundary_together(self):
        out = analyze(fixture([("A", 60), ("B", 18), ("C", 18), ("D", 4)]))
        self.assertEqual([r["exposure_rank"] for r in out["reasons"]], [1, 2, 2, 3])
        self.assertEqual([r["cumulative_exposure_pct"] for r in out["reasons"]],
                         [60, 96, 96, 100])
        self.assertEqual([r["investigate_first"] for r in out["reasons"]], [1, 1, 1, 0])
        self.assertEqual(out["priority_billed"], 96)

    def test_quality_gate_rejects_dirty_source(self):
        with self.assertRaisesRegex(ValueError, "Quality gate failed"):
            analyze(dirty_fixture(self.rows))

    def test_aggregates_multiple_claims_per_reason(self):
        out = analyze(fixture([("A", 30), ("B", 25), ("A", 45)]))
        self.assertEqual(out["reasons"][0]["denied_claims"], 2)
        self.assertEqual(out["reasons"][0]["denied_billed"], 75)
        self.assertEqual(out["priority_billed"], 100)


if __name__ == "__main__":
    unittest.main()
