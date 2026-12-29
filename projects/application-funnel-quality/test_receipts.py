import unittest
from run_analysis import load_events
from receipt_reconciliation import load_receipts, reconcile


class ReceiptTests(unittest.TestCase):
    def setUp(self):
        self.events = load_events()
        self.receipts = load_receipts()

    def test_equal_totals_mask_exceptions(self):
        result = reconcile(self.events, self.receipts)
        keys = ("client_submits", "server_receipts", "matched", "client_only",
                "server_only", "net_difference", "unmatched_journeys")
        self.assertEqual([tuple(c[k] for k in keys) for c in result["cohorts"]],
                         [(3, 3, 3, 0, 0, 0, 0), (3, 3, 2, 1, 1, 0, 2)])
        exceptions = [(r["journey_id"], r["match_status"]) for r in result["detail"]
                      if r["match_status"] != "Matched"]
        self.assertEqual(exceptions, [("C02", "Client only"), ("C04", "Server only")])

    def test_exact_retry_and_multiple_receipts_count_once_at_journey_grain(self):
        result = reconcile(self.events, self.receipts + [self.receipts[0], ("NEW", "Baseline", "B01")])
        self.assertEqual(result["raw_receipt_rows"], 8)
        self.assertEqual(result["unique_receipt_ids"], 7)
        self.assertEqual(result["cohorts"][0]["server_receipts"], 3)

    def test_receipt_id_conflict(self):
        with self.assertRaisesRegex(ValueError, "Conflicting receipt ID"):
            reconcile(self.events, self.receipts + [("R001", "Baseline", "B02")])

    def test_journey_cohort_conflict(self):
        with self.assertRaisesRegex(ValueError, "Conflicting cohort"):
            reconcile(self.events, self.receipts + [("NEW", "Comparison", "B01")])

    def test_receipt_without_any_client_event(self):
        result = reconcile(self.events, self.receipts + [("NEW", "Comparison", "C99")])
        self.assertEqual(result["cohorts"][1]["server_only"], 2)
        self.assertIn({"cohort": "Comparison", "journey_id": "C99", "client_submit": 0,
                       "server_receipt": 1, "match_status": "Server only"}, result["detail"])

    def test_empty_receipt_extract_keeps_client_only_rows(self):
        result = reconcile(self.events, [])
        self.assertEqual(sum(c["client_only"] for c in result["cohorts"]), 6)


if __name__ == "__main__":
    unittest.main()
