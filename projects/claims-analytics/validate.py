"""Load the included synthetic CSV into SQLite, check validity, and run queries."""
import csv
import json
import sqlite3
from pathlib import Path
from datetime import date

ROOT = Path(__file__).resolve().parent

def main():
    with (ROOT / "claims.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert rows, "CSV is empty"
    for row in rows:
        date.fromisoformat(row["service_date"])
        assert row["claim_id"] and row["payer"] and row["service_type"]
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE claims (
      claim_id TEXT NOT NULL, service_date TEXT NOT NULL, payer TEXT NOT NULL,
      service_type TEXT NOT NULL, billed_amount INTEGER NOT NULL,
      paid_amount INTEGER NOT NULL, status TEXT NOT NULL, denial_reason TEXT
    )""")
    con.executemany("INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    [(r["claim_id"], r["service_date"], r["payer"], r["service_type"],
                      int(r["billed_amount"]), int(r["paid_amount"]), r["status"],
                      r["denial_reason"]) for r in rows])
    queries = [q.strip() for q in (ROOT / "queries.sql").read_text().split(";") if q.strip()]
    reports = [[dict(r) for r in con.execute(q)] for q in queries]
    assert len(reports) == 5
    assert all(x["failures"] == 0 for x in reports[-1]), reports[-1]
    kpi = reports[0][0]
    assert kpi["total_claims"] == len(rows)
    assert kpi["denied_claims"] == sum(r["status"] == "Denied" for r in rows)
    assert kpi["pending_claims"] == sum(r["status"] == "Pending" for r in rows)
    assert kpi["total_billed"] == sum(int(r["billed_amount"]) for r in rows)
    assert kpi["total_paid"] == sum(int(r["paid_amount"]) for r in rows)
    assert sum(r["claims"] for r in reports[1]) == len(rows)
    assert sum(r["claims"] for r in reports[2]) == len(rows)
    assert sum(r["denied_claims"] for r in reports[3]) == kpi["denied_claims"]
    assert sum(r["denied_billed"] for r in reports[3]) == kpi["denied_billed"]
    # Reconcile the detail query to the same reporting cohort without changing KPIs.
    detail_sql = (ROOT / "denial_detail.sql").read_text()
    def detail(month=None, payer=None, reason=None):
        return [dict(r) for r in con.execute(detail_sql, dict(month=month, payer=payer, reason=reason))]
    all_detail = detail()
    assert len(all_detail) == kpi["denied_claims"]
    assert sum(r["billed_amount"] for r in all_detail) == kpi["denied_billed"]
    march_detail = detail(month="2026-03", reason="Duplicate submission")
    assert [r["claim_id"] for r in march_detail] == ["C110", "C098", "C086"]
    assert sum(r["billed_amount"] for r in march_detail) == 1710
    commercial = detail(month="2026-03", payer="Commercial")
    assert len(commercial) == 3
    assert sum(r["billed_amount"] for r in commercial) == 625
    assert not detail(month="2026-03", payer="Commercial", reason="Duplicate submission")
    print(json.dumps(dict(zip(("kpis","monthly","payers","denial_reasons","quality_checks"),reports)), indent=2))
    print("PASS: drilldown row count and dollar reconciliation.")
    print("PASS: all CSV, SQL and reconciliation checks.")
    con.close()

if __name__ == "__main__":
    main()
