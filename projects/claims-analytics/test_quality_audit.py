"""Regression checks for clean, corrupt and overlapping-exception inputs."""
import unittest
from quality_audit import audit, dirty_fixture, load_claims, ROOT


class QualityAuditTests(unittest.TestCase):
    def setUp(self):
        self.rows = load_claims(ROOT / "claims.csv")

    def test_clean(self):
        result = audit(self.rows)
        self.assertEqual(result["gate"], "PASS")
        self.assertEqual(result["source"]["rows"], 120)
        self.assertEqual(result["distinct_nonblank_claim_ids"], 120)
        self.assertEqual(result["accepted"]["billed_parseable_usd"], 40800)
        self.assertEqual(result["accepted"]["paid_parseable_usd"], 22727)
        self.assertEqual(result["quarantined"]["rows"], 0)
        self.assertEqual(result["issues"], [])

    def test_dirty_fixture(self):
        result = audit(dirty_fixture(self.rows))
        self.assertEqual(result["gate"], "FAIL")
        self.assertEqual(result["source"]["rows"], 121)
        self.assertEqual(result["distinct_nonblank_claim_ids"], 120)
        self.assertEqual(result["duplicate_id_groups"], 1)
        self.assertEqual(result["failed_rule_counts"], {
            "DUPLICATE_ID": 2, "MISSING_REQUIRED": 1,
            "INVALID_AMOUNT": 1, "DENIAL_REASON_MISMATCH": 1,
        })
        self.assertEqual(result["accepted"]["rows"], 116)
        self.assertEqual(result["quarantined"]["rows"], 5)
        self.assertEqual(result["accepted"]["billed_parseable_usd"], 39780)
        self.assertEqual(result["accepted"]["paid_parseable_usd"], 22227)
        self.assertEqual(result["quarantined"]["billed_parseable_usd"], 1200)
        self.assertEqual(result["quarantined"]["paid_parseable_usd"], 559)
        self.assertTrue(all(v == 0 for v in result["partition_differences"].values()))
        self.assertTrue(all(v == 0 for v in result["accepted_vs_sql_differences"].values()))
        self.assertEqual(audit(self.rows)["gate"], "PASS")  # fixture did not mutate source

    def test_multiple_issues_count_row_once(self):
        row = dict(self.rows[0], billed_amount="n/a", service_date="2026-02-30",
                   denial_reason="", payer="")
        result = audit([row])
        self.assertEqual(result["quarantined"]["rows"], 1)
        self.assertEqual(result["source"]["unparseable_billed_rows"], 1)
        self.assertEqual(result["accepted"]["rows"], 0)
        self.assertEqual(result["failed_rule_counts"], {
            "MISSING_REQUIRED": 1, "INVALID_DATE": 1,
            "INVALID_AMOUNT": 1, "DENIAL_REASON_MISMATCH": 1,
        })
        self.assertTrue(all(v == 0 for v in result["partition_differences"].values()))

    def test_status_and_payment(self):
        result = audit([dict(self.rows[1], paid_amount="0"),
                        dict(self.rows[2], status="Unknown"),
                        dict(self.rows[3], paid_amount="-5")])
        self.assertEqual(result["failed_rule_counts"], {
            "PAYMENT_STATUS_MISMATCH": 1, "INVALID_STATUS": 1, "INVALID_AMOUNT": 1,
        })

    def test_empty_input_rejected(self):
        with self.assertRaises(ValueError):
            audit([])


if __name__ == "__main__":
    unittest.main()
