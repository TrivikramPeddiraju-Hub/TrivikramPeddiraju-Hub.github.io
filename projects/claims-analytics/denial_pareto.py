"""Run a quality-gated, reproducible denial exposure Pareto on fictional claims."""
import argparse
import csv
from contextlib import closing
import json
import sqlite3
import sys
from quality_audit import ROOT, FIELDS, audit, load_claims


def analyze(rows, month=None, payer=None):
    gate = audit(rows)
    if gate["gate"] != "PASS":
        raise ValueError("Quality gate failed; do not publish a Pareto.")
    params = {"month": month, "payer": payer}
    with closing(sqlite3.connect(":memory:")) as con:
        con.row_factory = sqlite3.Row
        con.execute("""CREATE TABLE claims (
            claim_id TEXT, service_date TEXT, payer TEXT, service_type TEXT,
            billed_amount INTEGER, paid_amount INTEGER, status TEXT, denial_reason TEXT
        )""")
        normalized = [{k: row[k].strip() for k in FIELDS} for row in rows]
        con.executemany("INSERT INTO claims VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        [tuple(r[k] for k in FIELDS) for r in normalized])
        result = [dict(r) for r in con.execute(
            (ROOT / "denial_pareto.sql").read_text(), params)]
    # Independently compute cohort totals from the validated source.
    denied = [r for r in normalized if r["status"] == "Denied"
              and (month is None or r["service_date"][:7] == month)
              and (payer is None or r["payer"] == payer)]
    dollars = sum(int(r["billed_amount"]) for r in denied)
    if len(denied) != sum(r["denied_claims"] for r in result) or dollars != sum(
            r["denied_billed"] for r in result):
        raise RuntimeError("Pareto reconciliation failed.")
    if result and (result[-1]["cumulative_billed"] != dollars or
                   result[-1]["cumulative_exposure_pct"] != 100.0):
        raise RuntimeError("Cumulative exposure reconciliation failed.")
    first = [r for r in result if r["investigate_first"]]
    return {"filter": params, "denied_claims": len(denied), "denied_billed": dollars,
            "priority_reasons": len(first),
            "priority_billed": sum(r["denied_billed"] for r in first),
            "reasons": result}


CSV_FIELDS = ("service_month_filter", "payer_filter", "denial_reason",
              "denied_claims", "denied_billed", "exposure_rank",
              "total_denied_billed", "total_denied_claims", "cumulative_billed",
              "claim_share_pct", "exposure_share_pct", "cumulative_exposure_pct",
              "investigate_first")


def write_csv(report, destination):
    """Export one fixed reporting cohort for Power BI or Excel."""
    writer = csv.DictWriter(destination, fieldnames=CSV_FIELDS)
    writer.writeheader()
    for row in report["reasons"]:
        writer.writerow(dict(row, service_month_filter=report["filter"]["month"] or "All",
                             payer_filter=report["filter"]["payer"] or "All"))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--month", help="Service month, YYYY-MM")
    p.add_argument("--payer", help="Exact payer name (e.g. Commercial)")
    p.add_argument("--csv", action="store_true", help="Export a fixed-cohort CSV to stdout")
    args = p.parse_args()
    try:
        report = analyze(load_claims(ROOT / "claims.csv"), args.month, args.payer)
    except (ValueError, OSError, RuntimeError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    if args.csv:
        write_csv(report, sys.stdout)
    else:
        print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
