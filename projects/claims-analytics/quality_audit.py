"""Read-only quality audit for the fictional claims portfolio (Python + SQLite)."""
import argparse
import csv
from collections import Counter
from contextlib import closing
from datetime import date
import json
from pathlib import Path
import re
import sqlite3
import sys

ROOT = Path(__file__).resolve().parent
FIELDS = ("claim_id", "service_date", "payer", "service_type", "billed_amount",
          "paid_amount", "status", "denial_reason")


def load_claims(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("Unexpected CSV header; use the included claims schema.")
        rows = list(reader)
    if not rows:
        raise ValueError("Empty claims file.")
    if any(None in row or any(row[field] is None for field in FIELDS) for row in rows):
        raise ValueError("Malformed CSV record: wrong number of fields.")
    return rows


def whole_dollars(value):
    # The demo schema uses whole USD, capped at 12 digits for staging.
    # Do not let SQLite CAST silently convert malformed text to zero.
    return int(value) if re.fullmatch(r"-?[0-9]{1,12}", value) else None


def iso_date(value):
    try:
        return int(date.fromisoformat(value).isoformat() == value)
    except ValueError:
        return 0


def dirty_fixture(rows):
    """Inject four deliberate defects in a COPY of the included fictional data."""
    copy = [dict(row) for row in rows]
    by_id = {row["claim_id"]: row for row in copy}
    copy.append(dict(by_id["C001"]))
    by_id["C002"]["payer"] = ""
    by_id["C003"]["paid_amount"] = "161"
    by_id["C007"]["denial_reason"] = ""
    return copy


def summarize(rows):
    return {
        "rows": len(rows),
        "billed_parseable_usd": sum(r[5] for r in rows if r[5] is not None),
        "paid_parseable_usd": sum(r[6] for r in rows if r[6] is not None),
        "unparseable_billed_rows": sum(r[5] is None for r in rows),
        "unparseable_paid_rows": sum(r[6] is None for r in rows),
    }


def audit(rows):
    if not rows:
        raise ValueError("Empty claims dataset.")
    staged = []
    for n, raw in enumerate(rows, 1):
        values = [raw[field].strip() for field in FIELDS]
        values[4] = whole_dollars(values[4])
        values[5] = whole_dollars(values[5])
        staged.append((n, *values, iso_date(values[1])))

    with closing(sqlite3.connect(":memory:")) as con:
        con.row_factory = sqlite3.Row
        con.execute("""CREATE TABLE staging (
            row_number INTEGER PRIMARY KEY, claim_id TEXT, service_date TEXT,
            payer TEXT, service_type TEXT, billed_amount INTEGER, paid_amount INTEGER,
            status TEXT, denial_reason TEXT, date_valid INTEGER
        )""")
        con.executemany("INSERT INTO staging VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", staged)
        issues = [dict(r) for r in con.execute((ROOT / "quality_checks.sql").read_text())]
        rejected_ids = {r["row_number"] for r in issues}
        con.execute("CREATE TABLE rejected (row_number INTEGER PRIMARY KEY)")
        con.executemany("INSERT INTO rejected VALUES (?)", [(n,) for n in sorted(rejected_ids)])
        report = dict(con.execute("""
            SELECT COUNT(*) AS rows,
                   COALESCE(SUM(billed_amount), 0) AS billed_parseable_usd,
                   COALESCE(SUM(paid_amount), 0) AS paid_parseable_usd
            FROM staging WHERE row_number NOT IN (SELECT row_number FROM rejected)
        """).fetchone())

    good = [r for r in staged if r[0] not in rejected_ids]
    bad = [r for r in staged if r[0] in rejected_ids]
    source, accepted, quarantined = map(summarize, (staged, good, bad))
    # Verify both the partition and the independently computed report totals.
    differences = {k: source[k] - accepted[k] - quarantined[k] for k in source}
    report_differences = {k: accepted[k] - report[k] for k in report}
    reconciled = all(v == 0 for v in (*differences.values(), *report_differences.values()))
    duplicate_groups = len({r["claim_id"] for r in issues if r["rule"] == "DUPLICATE_ID"})
    return {
        "gate": "PASS" if not issues and reconciled else "FAIL",
        "source": source,
        "distinct_nonblank_claim_ids": len({r[1] for r in staged if r[1]}),
        "accepted": accepted,
        "quarantined": quarantined,
        "duplicate_id_groups": duplicate_groups,
        "failed_rule_counts": dict(sorted(Counter(r["rule"] for r in issues).items())),
        "issues": issues,
        "partition_differences": differences,
        "accepted_vs_sql_differences": report_differences,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, default=ROOT / "claims.csv")
    parser.add_argument("--demo-dirty", action="store_true",
                        help="Inject defects in memory using the included synthetic CSV.")
    args = parser.parse_args()
    try:
        if args.demo_dirty and args.csv.resolve() != ROOT / "claims.csv":
            raise ValueError("--demo-dirty requires the included synthetic CSV.")
        rows = load_claims(args.csv)
        result = audit(dirty_fixture(rows) if args.demo_dirty else rows)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0 if result["gate"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
