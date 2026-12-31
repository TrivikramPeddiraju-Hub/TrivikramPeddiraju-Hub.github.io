"""Reproducible fictional application funnel case study; no external dependencies."""
import argparse
import csv
from contextlib import closing
from html import escape
import json
from pathlib import Path
import re
import sqlite3
from receipt_reconciliation import load_receipts, reconcile

ROOT = Path(__file__).resolve().parent
FIELDS = ["event_id", "cohort", "journey_id", "event_type", "event_minute"]


def load_events(path=ROOT / "events.csv"):
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != FIELDS:
            raise ValueError("Invalid event CSV header")
        result = []
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ValueError("Malformed CSV row")
            event_id, cohort, journey_id, kind, minute = [row[k].strip() for k in FIELDS]
            if not event_id or not cohort or not journey_id or kind not in {"view", "start", "submit"}:
                raise ValueError("Missing ID/cohort/journey or invalid event type")
            if not re.fullmatch(r"[0-9]{1,9}", minute):
                raise ValueError("Event minute must be a nonnegative integer")
            result.append((event_id, cohort, journey_id, kind, int(minute)))
        return result


def analyze(rows):
    if not rows:
        raise ValueError("Empty event dataset")
    by_id, journey_cohorts = {}, {}
    for row in rows:
        event_id, cohort, journey, kind, minute = row
        if event_id in by_id and by_id[event_id] != row:
            raise ValueError(f"Conflicting event ID: {event_id}")
        if journey in journey_cohorts and journey_cohorts[journey] != cohort:
            raise ValueError(f"Journey assigned to multiple cohorts: {journey}")
        by_id[event_id] = row
        journey_cohorts[journey] = cohort
    with closing(sqlite3.connect(":memory:")) as con:
        con.row_factory = sqlite3.Row
        con.execute("""CREATE TABLE raw_events(event_id TEXT, cohort TEXT, journey_id TEXT,
                    event_type TEXT, event_minute INTEGER)""")
        con.executemany("INSERT INTO raw_events VALUES (?, ?, ?, ?, ?)", rows)
        cohorts = [dict(row) for row in con.execute((ROOT / "funnel.sql").read_text())]
    return {"raw_events": len(rows), "unique_events": len(by_id),
            "exact_retries": len(rows) - len(by_id), "cohorts": cohorts}


def pct(count, total):
    return "N/A" if not total else f"{100 * count / total:.0f}%"


def report_html(result, reconciliation):
    # Static browser report generated from the actual SQL output.
    def cards():
        for c in result["cohorts"]:
            label = escape(c["cohort"])
            lines = []
            for title, key in [("Viewed", "views"), ("Recorded start", "started_among_viewed"),
                               ("Recorded submit", "submitted_among_viewed"),
                               ("Complete ordered journey", "ordered_submits")]:
                n, total = c[key], c["views"]
                ratio = 0 if not total else n / total * 100
                lines.append(f'<div class="metric"><span>{title}</span><b>{n} / {total} ({pct(n,total)})</b></div>'
                             f'<div class="track" aria-hidden="true"><i style="width:{ratio:.3f}%"></i></div>')
            yield f'<section class="card"><h2>{label}</h2>{"".join(lines)}<p class="warning">Unpaired submit journeys: <strong>{c["unpaired_submit_journeys"]}</strong></p><p class="note">Observed journeys: {c["observed_starts"]} starts, {c["observed_submits"]} submits. Missing view: {c["journeys_missing_view"]}.</p></section>'

    def receipt_section():
        summary = "".join(
            f'<tr><th scope="row">{escape(c["cohort"])}</th><td>{c["client_submits"]}</td><td>{c["server_receipts"]}</td><td>{c["matched"]}</td><td>{c["net_difference"]}</td><td>{c["unmatched_journeys"]}</td></tr>'
            for c in reconciliation["cohorts"]
        )
        exceptions = "".join(
            f'<tr><td>{escape(r["cohort"])}</td><th scope="row">{escape(r["journey_id"])}</th><td>{escape(r["match_status"])}</td></tr>'
            for r in reconciliation["detail"] if r["match_status"] != "Matched"
        ) or '<tr><td colspan="3">No unmatched journeys.</td></tr>'
        return f"""
<section class="card section" id="receipt-check"><h2>Cross-check with independent server receipts</h2>
<p>Both cohorts show equal client and server counts, but equal totals can hide offsetting errors. Match the journey IDs, not just the headline counts.</p>
<div class="table-scroll" role="region" aria-label="Reconciliation summary" tabindex="0"><table><caption>Distinct submitted journeys by source</caption>
<thead><tr><th scope="col">Cohort</th><th scope="col">Client</th><th scope="col">Server</th><th scope="col">Matched</th><th scope="col">Net difference</th><th scope="col">Unmatched</th></tr></thead><tbody>{summary}</tbody></table></div>
<h3>Unmatched journeys</h3>
<div class="table-scroll" role="region" aria-label="Reconciliation exceptions" tabindex="0"><table><caption>Investigate these fictional records</caption>
<thead><tr><th scope="col">Cohort</th><th scope="col">Journey</th><th scope="col">Status</th></tr></thead><tbody>{exceptions}</tbody></table></div>
<p class="warning">Comparison has a zero net difference yet two unmatched journeys: one client-only and one server-only.</p>
<p class="note">A client-only record may indicate a failed submission or an incomplete receipt extract; a server-only record may indicate missing tracking. This fixture demonstrates discrepancies, not their causes. Receipt matching is at journey grain, not transaction grain.</p>
<p class="links"><a href="server_receipts.csv" download>Fictional server receipts (CSV)</a><a href="receipt_reconciliation.sql">Reconciliation SQL</a></p></section>
"""

    return """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Application Funnel Quality | Analytics Portfolio</title>
<meta name="description" content="Synthetic SQL product analytics case study: ordered funnel, duplicate events and independent receipt reconciliation.">
<link rel="canonical" href="https://trivikrampeddiraju-hub.github.io/projects/application-funnel-quality/">
<meta property="og:type" content="website"><meta property="og:title" content="Application Funnel Quality | Trivikram Peddiraju"><meta property="og:description" content="Synthetic SQL product analytics case study: ordered funnel, duplicate events and independent receipt reconciliation."><meta property="og:url" content="https://trivikrampeddiraju-hub.github.io/projects/application-funnel-quality/"><meta property="og:image" content="https://trivikrampeddiraju-hub.github.io/assets/share-funnel.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="Application funnel preview: 25 fictional events, two unmatched journeys"><meta name="twitter:card" content="summary_large_image">

<style>
*{box-sizing:border-box}body{margin:0;background:#f3f7f6;color:#143c43;font:16px/1.55 system-ui,sans-serif}a{color:#007e78;font-weight:700}header{background:#143c43;color:white;padding:36px 22px}header a{color:#a6e7d9}header div,main{max-width:980px;margin:auto}h1{font-size:clamp(2rem,6vw,3.3rem);line-height:1.1;letter-spacing:-.045em;margin:14px 0}header p{color:#c9e3df;max-width:700px}main{padding:26px 20px 42px}.label{font-size:13px;text-transform:uppercase;letter-spacing:.1em;color:#a6e7d9}.summary{background:#e2efea;border-left:4px solid #007e78;padding:15px 17px;margin-bottom:20px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}.card{min-width:0;background:white;border:1px solid #d6e1df;border-radius:12px;padding:20px}h2{font-size:1.25rem;margin:0 0 18px}.metric{display:flex;justify-content:space-between;gap:10px;font-size:14px;margin-top:14px}.metric b{text-align:right}.track{height:10px;border-radius:5px;background:#e4efeb;margin-top:5px}.track i{height:100%;background:#1d8b80;display:block;border-radius:5px}.warning{background:#fff1df;border-radius:6px;padding:10px;margin-top:20px}.note,footer{color:#52666d;font-size:14px}.section{margin-top:20px}.table-scroll{overflow-x:auto;margin:12px 0}table{width:100%;border-collapse:collapse;font-size:14px}caption{text-align:left;font-weight:650;color:#52666d;padding:5px 0}th,td{padding:10px 9px;border-bottom:1px solid #d6e1df;text-align:left;white-space:nowrap}thead th{background:#e4efeb}h3{font-size:1rem;margin-top:20px}.links{display:flex;flex-wrap:wrap;gap:16px}footer{margin-top:24px}@media(max-width:630px){.grid{grid-template-columns:1fr}.card{padding:16px}.metric{font-size:13px}}
</style></head><body><header><div><a href="../../">← Portfolio</a><p class="label">Independent demo · Synthetic events</p><h1>Application funnel quality</h1><p>How can a product analyst tell whether a fall in recorded starts reflects behavior or a tracking gap?</p></div></header><main>
""" + f'<p class="summary"><strong>{result["raw_events"]} raw events · {result["unique_events"]} unique · {result["exact_retries"]} exact retry removed</strong><br>Counts use unique fictional journeys, not raw clicks.</p><div class="grid">{"".join(cards())}</div>' + """
<section class="card section"><h2>What the data suggests</h2><p>In the included illustrative fixture, recorded starts fall from 67% to 33%, while recorded submissions remain at 50%. One comparison journey has a submit without an earlier start. That is a warning to investigate instrumentation, not proof of a behavior change or a diagnosed tracking bug.</p><p>Check client event delivery and compare server-side submission receipts by journey before drawing conclusions. The strict funnel counts only view → start → submit in time order; it does not invent missing steps.</p></section>
""" + receipt_section() + """
<section class="card section"><h2>Practice validating AI output</h2><p>Try a ten-minute prompt comparison using the fictional reconciliation data, then score each response against SQL.</p><a href="ai-summary-check.html">Open AI Summary Quality Check ↗</a></section>
<p class="links"><a href="events.csv" download>Sample events (CSV)</a><a href="funnel.sql">SQLite query</a><a href="https://github.com/TrivikramPeddiraju-Hub/TrivikramPeddiraju-Hub.github.io/tree/main/projects/application-funnel-quality">Code, tests and methodology</a></p><footer>AI-assisted independent analytics practice. All journeys are fictional; no real application activity or external service data. This small example is not an experiment or a production dashboard.</footer>
</main></body></html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-report", action="store_true",
                        help="Regenerate index.html from the included fixture.")
    args = parser.parse_args()
    events = load_events()
    result = analyze(events)
    receipts = reconcile(events, load_receipts())
    print(json.dumps({**result, 'receipt_reconciliation': receipts}, indent=2))
    if args.write_report:
        (ROOT / "index.html").write_text(report_html(result, receipts), encoding="utf-8")


if __name__ == "__main__":
    main()
