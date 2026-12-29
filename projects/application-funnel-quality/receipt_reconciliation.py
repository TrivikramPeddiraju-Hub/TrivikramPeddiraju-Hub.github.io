"""Reconcile fictional client submission events with independent server receipts."""
import csv
from contextlib import closing
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent
FIELDS = ["receipt_id", "cohort", "journey_id"]


def load_receipts(path=ROOT / "server_receipts.csv"):
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != FIELDS:
            raise ValueError("Invalid server receipt CSV header")
        rows = []
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError("Malformed receipt CSV record")
            values = tuple(row[field].strip() for field in FIELDS)
            if not all(values):
                raise ValueError("Receipt ID, cohort and journey are required")
            rows.append(values)
        return rows


def reconcile(events, receipts):
    """Input events have already passed the funnel's ID/cohort checks."""
    cohorts_by_journey = {journey: cohort for _, cohort, journey, _, _ in events}
    receipt_ids = {}
    for row in receipts:
        rid, cohort, journey = row
        if rid in receipt_ids and receipt_ids[rid] != row:
            raise ValueError(f"Conflicting receipt ID: {rid}")
        if journey in cohorts_by_journey and cohorts_by_journey[journey] != cohort:
            raise ValueError(f"Conflicting cohort on receipt: {journey}")
        receipt_ids[rid] = row
        cohorts_by_journey[journey] = cohort
    with closing(sqlite3.connect(":memory:")) as con:
        con.row_factory = sqlite3.Row
        con.execute("CREATE TABLE raw_events(event_id TEXT, cohort TEXT, journey_id TEXT, event_type TEXT, event_minute INTEGER)")
        con.execute("CREATE TABLE server_receipts(receipt_id TEXT, cohort TEXT, journey_id TEXT)")
        con.executemany("INSERT INTO raw_events VALUES (?, ?, ?, ?, ?)", events)
        con.executemany("INSERT INTO server_receipts VALUES (?, ?, ?)", receipt_ids.values())
        detail = [dict(r) for r in con.execute((ROOT / "receipt_reconciliation.sql").read_text())]
    cohorts = []
    for cohort in sorted(set(cohorts_by_journey.values())):
        rows = [r for r in detail if r["cohort"] == cohort]
        counts = {"cohort": cohort,
                  "client_submits": sum(r["client_submit"] for r in rows),
                  "server_receipts": sum(r["server_receipt"] for r in rows),
                  "matched": sum(r["match_status"] == "Matched" for r in rows),
                  "client_only": sum(r["match_status"] == "Client only" for r in rows),
                  "server_only": sum(r["match_status"] == "Server only" for r in rows)}
        counts["net_difference"] = counts["client_submits"] - counts["server_receipts"]
        counts["unmatched_journeys"] = counts["client_only"] + counts["server_only"]
        client_keys = {j for _, c, j, kind, _ in events if c == cohort and kind == "submit"}
        server_keys = {j for _, c, j in receipt_ids.values() if c == cohort}
        # Independently reconcile SQL output against source key sets.
        if (counts["client_submits"], counts["server_receipts"], counts["matched"],
                counts["client_only"], counts["server_only"]) != (
                len(client_keys), len(server_keys), len(client_keys & server_keys),
                len(client_keys - server_keys), len(server_keys - client_keys)):
            raise AssertionError(f"Reconciliation mismatch for {cohort}")
        cohorts.append(counts)
    return {"raw_receipt_rows": len(receipts), "unique_receipt_ids": len(receipt_ids),
            "cohorts": cohorts, "detail": detail}
