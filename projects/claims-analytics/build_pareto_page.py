"""Build static, mobile-friendly claim exposure comparison from the audited SQL."""
import argparse
from html import escape
import io
from denial_pareto import analyze, write_csv
from quality_audit import ROOT, load_claims

SOURCE = "https://github.com/TrivikramPeddiraju-Hub/TrivikramPeddiraju-Hub.github.io/tree/main/projects/claims-analytics"


def money(n):
    return f"${n:,}"


def top_three(report):
    return 100 * sum(r["denied_billed"] for r in report["reasons"][:3]) / report["denied_billed"] if report["denied_billed"] else 0


def cohort_card(title, report):
    return (f'<article class="summary"><h2>{escape(title)}</h2>'
            f'<strong>{top_three(report):.2f}%</strong><span>Exposure from top three reasons</span>'
            f'<p>{money(report["denied_billed"])} · {report["denied_claims"]} denied claims</p>'
            f'<p>80% rule: {report["priority_reasons"]} reasons · {money(report["priority_billed"])}</p></article>')


def reason_cards(report):
    entries = []
    for row in report["reasons"]:
        share = row["cumulative_exposure_pct"]
        label = "Investigate first" if row["investigate_first"] else "Later review"
        style = "priority" if row["investigate_first"] else "later"
        entries.append(f'''<li class="reason">
<div class="reason-title"><h3>{escape(row["denial_reason"])}</h3><span class="{style}">{label}</span></div>
<div class="reason-metrics"><span>{row["denied_claims"]} denied claims · <b>{money(row["denied_billed"])}</b></span><b>{share:.2f}% cumulative</b></div>
<div class="track" aria-hidden="true"><div class="progress" style="width:{share:.2f}%"></div><div class="threshold"></div></div>
</li>''')
    return "\n".join(entries)


def render(feb, all_months):
    counts = {r["denied_claims"] for r in feb["reasons"]}
    if len(counts) == 1:
        count = next(iter(counts))
        count_note = f"In February, all {len(feb['reasons'])} denial reasons have {count} claims each."
    else:
        count_note = "Compare claim counts with billed dollars before ranking reasons."
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Denial Exposure Pareto | Trivikram Peddiraju</title>
<meta name="description" content="A fictional healthcare claims exposure comparison from quality-gated SQL, with a downloadable Power BI CSV sample.">
<style>
:root{{--ink:#123039;--muted:#547078;--bg:#f3f7f6;--line:#dbe6e3;--teal:#007e78;--deep:#143c43}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--ink);font:15px/1.55 system-ui,sans-serif}}header{{background:var(--deep);color:white;padding:30px 18px}}header>div,main{{width:min(100%,860px);margin:auto}}header a{{color:#a6e7d9;text-decoration:none}}h1{{font-size:clamp(2rem,5vw,3rem);margin:12px 0 8px;line-height:1.15;letter-spacing:-.04em}}h2,h3,p{{margin:0}}header p{{color:#c9e3df}}main{{padding:24px 16px 42px}}a{{color:var(--teal);font-weight:700}}a:focus-visible{{outline:3px solid #e5a04c;outline-offset:3px}}.tag{{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#a6e7d9}}.comparison{{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin:14px 0}}.summary,.panel{{background:white;border:1px solid var(--line);border-radius:12px;padding:18px;min-width:0}}.summary h2{{font-size:16px}}.summary strong{{font-size:clamp(2rem,5vw,2.8rem);display:block;line-height:1.3;color:var(--teal);letter-spacing:-.04em}}.summary span,.summary p,.muted{{color:var(--muted);font-size:13px}}.summary p{{margin-top:6px}}.insight{{background:#e7f2ee;border-left:4px solid var(--teal);padding:14px 16px;margin:14px 0}}.panel{{margin-top:16px}}.panel h2{{margin-bottom:8px;font-size:1.2rem}}.reason-list{{padding:0;list-style:none;margin:8px 0}}.reason{{border-top:1px solid var(--line);padding:13px 0}}.reason-title,.reason-metrics{{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}}.reason-title h3{{font-size:15px}}.reason-metrics{{font-size:13px;margin:6px 0}}.priority,.later{{font-size:12px;border-radius:4px;padding:3px 6px;font-weight:650}}.priority{{background:#dff2e9;color:#145b49}}.later{{background:#edf1f3;color:#475b67}}.track{{background:#e4efeb;height:14px;border-radius:4px;position:relative;overflow:hidden}}.progress{{background:#1d8b80;height:100%}}.threshold{{left:80%;height:100%;position:absolute;border-left:2px solid #143c43;top:0}}.legend{{font-size:12px;color:var(--muted)}}.download{{display:inline-block;padding:12px 16px;margin:12px 0;background:var(--teal);color:white;border-radius:8px;text-decoration:none}}ol{{padding-left:20px}}li+li{{margin-top:6px}}footer{{margin-top:22px;color:var(--muted);font-size:12px}}@media(max-width:420px){{.comparison{{grid-template-columns:1fr}}.summary,.panel{{padding:14px}}}}
</style></head><body>
<header><div><a href="index.html">← Claims dashboard</a><p class="tag">Independent demo · Synthetic data</p><h1>Which denials should we investigate first?</h1><p>Rank billed exposure with a SQL Pareto analysis, not just claim counts.</p></div></header>
<main><p class="muted">Fixed snapshots · All payers · January–March 2026 vs. February 2026</p>
<section class="comparison" aria-label="Cohort comparison">{cohort_card("All months", all_months)}{cohort_card("February", feb)}</section>
<p class="insight">{count_note} By billed dollars, the top three cover <b>{top_three(feb):.2f}%</b> of exposure, compared with <b>{top_three(all_months):.2f}%</b> across all months. An 80% prioritization rule selects {feb["priority_reasons"]} February reasons but {all_months["priority_reasons"]} overall. The right cutoff can depend on the cohort.</p>
<section class="panel" aria-labelledby="feb-title"><h2 id="feb-title">February detail</h2><p class="muted">Ranked by denied billed dollars. Bars show cumulative share; dark marker = 80%.</p>
<ol class="reason-list">{reason_cards(feb)}</ol>
<p class="legend">Include the entire rank group that crosses 80%. Equal dollar totals share a rank.</p></section>
<section class="panel" aria-labelledby="bi-title"><h2 id="bi-title">Recreate the chart in Power BI</h2><p>Start with this ready-made CSV, generated from the same audited SQL. No Python installation needed to use it.</p>
<a class="download" href="february_pareto.csv" download>↓ Download February CSV</a>
<ol><li>Open Power BI Desktop and import the CSV using Text/CSV.</li><li>Use a line and clustered column chart: denial_reason as X-axis, denied_billed as columns, cumulative_exposure_pct as line.</li><li>Sort by denied_billed descending. Use a 0–100 secondary axis for cumulative exposure (already 0–100, not a decimal fraction).</li></ol>
<p class="muted">This is precomputed for one fixed cohort; filtering or combining snapshots does not recalculate the rank. Do not sum the repeated total fields. The Power BI Desktop recreation itself has not been executed.</p>
<p><a href="{SOURCE}#sql-window-functions-denial-exposure-pareto">SQL, Python and validation guide</a></p></section>
<footer>AI-assisted personal practice project using entirely fictional claims. Billed exposure is not measured revenue recovery, loss or savings.</footer></main></body></html>
'''


def outputs(rows):
    feb = analyze(rows, "2026-02")
    all_months = analyze(rows)
    buf = io.StringIO(newline="")
    write_csv(feb, buf)
    # Normalize CSV line endings for stable generated repository text.
    return {"pareto.html": render(feb, all_months),
            "february_pareto.csv": buf.getvalue().replace("\r\n", "\n")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify generated files are current")
    args = parser.parse_args()
    for name, content in outputs(load_claims(ROOT / "claims.csv")).items():
        target = ROOT / name
        if args.check:
            if not target.exists() or target.read_text(encoding="utf-8") != content:
                raise SystemExit(f"Stale or missing generated file: {name}")
        else:
            target.write_text(content, encoding="utf-8")
    print("PASS: February CSV and Pareto page are current.")


if __name__ == "__main__":
    main()
