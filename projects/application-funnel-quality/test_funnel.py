import unittest
from run_analysis import analyze, load_events, report_html, ROOT
from receipt_reconciliation import reconcile, load_receipts


class FunnelTests(unittest.TestCase):
    def setUp(self):
        self.events = load_events()

    def test_fixture(self):
        r = analyze(self.events)
        self.assertEqual((r["raw_events"], r["unique_events"], r["exact_retries"]), (25, 24, 1))
        keys = ("views", "observed_starts", "observed_submits", "ordered_starts",
                "ordered_submits", "unpaired_submit_journeys", "journeys_missing_view")
        self.assertEqual([tuple(c[k] for k in keys) for c in r["cohorts"]],
                         [(6, 4, 3, 4, 3, 0, 0), (6, 2, 3, 2, 2, 1, 0)])

    def test_conflicting_id_rejected(self):
        bad = (*self.events[0][:4], 99)
        with self.assertRaisesRegex(ValueError, "Conflicting event ID"):
            analyze(self.events + [bad])

    def test_cohort_conflict_rejected(self):
        event_id, _, journey, kind, minute = self.events[0]
        with self.assertRaisesRegex(ValueError, "multiple cohorts"):
            analyze(self.events + [("NEW", "Other", journey, kind, minute)])

    def test_retries_and_repeated_events_do_not_inflate_journeys(self):
        same_journey_view = ("NEW", "Baseline", "B01", "view", 0)
        c = analyze(self.events + [same_journey_view, same_journey_view])
        self.assertEqual(c["cohorts"][0]["views"], 6)
        self.assertEqual(c["exact_retries"], 2)

    def test_order_and_missing_view(self):
        r = analyze([("a", "A", "1", "view", 2), ("b", "A", "1", "start", 1),
                     ("c", "A", "1", "submit", 1), ("d", "A", "2", "submit", 3)])
        c = r["cohorts"][0]
        self.assertEqual((c["observed_starts"], c["observed_submits"]), (1, 2))
        self.assertEqual((c["ordered_starts"], c["ordered_submits"]), (0, 0))
        self.assertEqual((c["unpaired_submit_journeys"], c["journeys_missing_view"]), (2, 1))

    def test_published_report_matches_sql(self):
        self.assertEqual((ROOT / "index.html").read_text(encoding="utf-8"),
                         report_html(analyze(self.events), reconcile(self.events, load_receipts())))


if __name__ == "__main__":
    unittest.main()
