# Claims denial analytics — SQL + Power BI starter

A small, independent analytics lab exploring claim outcomes and denial patterns. All 120 claims are fictional; no patient, employer or production data is included. This AI-assisted practice project is not a past employer deliverable.

**[Interactive browser dashboard](https://trivikrampeddiraju-hub.github.io/projects/claims-analytics/)** · [Sample CSV](claims.csv) · [SQL](queries.sql) · [Power BI setup](#build-in-power-bi-desktop)

## Business question

Which service months and payers have the highest denial rates, and which reasons represent the most billed dollars? A revenue cycle team could use the answers to decide where to investigate authorization, eligibility, coding and duplicate-submission workflows.

## Dataset

120 fictional claims (January–March 2026), one row per claim. Amounts are whole USD.

| Column | Meaning |
|---|---|
| claim_id | Unique fictional claim reference |
| service_date | Date of service, used for monthly grouping |
| payer | Commercial, Medicare or Medicaid (fictional grouping) |
| service_type | Type of service |
| billed_amount | Amount billed |
| paid_amount | Amount received so far |
| status | Paid, Denied or Pending |
| denial_reason | Present only on denied claims |

### KPI definitions

- Total claims = all rows.
- Denial rate = denied claims / (paid + denied claims). Excludes pending claims. Return blank if nothing has been adjudicated.
- Denied billed = billed amount of denied claims. This is exposure, not recoverable revenue or loss.
- Paid-to-billed = paid amount / billed amount for all selected claims. This is a simple ratio, not an adjusted net collection rate.

All metrics respect the selected month and payer. Service-month cohorts are point-in-time snapshots rather than date-of-payment or date-of-denial reporting.

## Run SQL and validate the data

Requires only Python 3 (standard library) and the files in this directory.

```bash
python validate.py
node analytics.test.js # optional Node.js test for the browser KPI logic
```

The Python script loads the CSV into an in-memory SQLite table, runs the four reporting queries and a quality gate, and prints the results. The query file demonstrates conditional aggregation, grouped metrics, denominator protection and reconciliation without needing a database server.

Start the browser preview locally if desired:

```bash
python -m http.server 8000
```

Then visit http://localhost:8000/ in your browser. The preview reads the same CSV used by SQL and Power BI.

## Build in Power BI Desktop

The interactive browser preview is HTML and JavaScript, **not** a published Power BI report or PBIX. To recreate it in Power BI Desktop:

1. Download `claims.csv`. Select **Get data → Text/CSV → Load**. Name the table `Claims`.
2. Set service_date to Date; billed_amount and paid_amount to Whole number. Set the other fields to Text.
3. Add this calculated column for month selection (sort ascending):

```dax
Service Month = FORMAT(Claims[service_date], "yyyy-MM")
```

4. Add the following as separate measures using **Modeling → New measure**. Each is a separate DAX measure, not one combined expression.

```dax
Total Claims = COUNTROWS(Claims)

Denied Claims = CALCULATE([Total Claims], KEEPFILTERS(Claims[status] = "Denied"))

Pending Claims = CALCULATE([Total Claims], KEEPFILTERS(Claims[status] = "Pending"))

Adjudicated Claims = CALCULATE([Total Claims], KEEPFILTERS(Claims[status] IN {"Paid", "Denied"}))

Denial Rate = DIVIDE([Denied Claims], [Adjudicated Claims])

Total Billed = SUM(Claims[billed_amount])

Total Paid = SUM(Claims[paid_amount])

Denied Billed = CALCULATE([Total Billed], KEEPFILTERS(Claims[status] = "Denied"))

Paid to Billed = DIVIDE([Total Paid], [Total Billed])
```

5. Create cards for Total Claims, Denial Rate, Denied Billed and Total Paid. Format currency and percentage measures appropriately.
6. Add a line chart with Service Month and Denial Rate; a bar chart with payer and Denial Rate; and a bar chart with denial_reason and Denied Billed (filter out blank reasons). Add slicers for Service Month and payer.
7. Keep all filters cleared and compare the totals to the baseline below, then filter a month and check the SQL monthly result. No real Power BI runtime is required for the SQL/JavaScript checks, and the DAX setup has not been executed in Power BI Desktop.

## Baseline results

| Measure | Expected value |
|---|---:|
| Total claims | 120 |
| Denied claims | 24 |
| Pending claims | 5 |
| Denial rate | 20.87% (24 / 115) |
| Total billed | $40,800 |
| Total paid | $22,727 |
| Denied billed | $8,015 |
| Paid-to-billed | 55.70% |

January denial rate is 13.51% (5/37); February is 20.51% (8/39); March is 28.21% (11/39). For this fictional dataset, the trend is a starting point for investigation, not proof of a causal increase. Compare equal claim maturity windows and actual denial reasons before recommending a process change.

## Claim-level drilldown and investigation

Open the live dashboard and scroll to **Denied claim details**. The table shows the fictional claim IDs, dates, payer, service type, reason and billed dollars behind denial aggregates. The global month and payer filters apply everywhere; the reason dropdown changes only the table, preserving the denominator of the headline denial rate.

### One-minute walkthrough

1. With filters cleared, compare denials by count and by billed exposure: missing authorization leads by count (7), while duplicate submission leads by billed exposure ($2,620 across 6). Those rankings answer different questions.
2. Select **2026-03**. The denial rate is 11 / 39 adjudicated claims (28.21%). There is $3,680 in total denied billed exposure.
3. Choose **Duplicate submission** in the detail-only dropdown. The table returns C110, C098 and C086, totaling $1,710 (46.5% of March denied billed exposure). The headline denial rate and total exposure remain 28.21% and $3,680.
4. Select **Commercial** while retaining the month and reason. The detail table has no matches, but the March Commercial cohort still has 3 / 13 denied claims (23.08%) and $625 denied billed exposure. Reset clears all three filters.
5. In a live business setting, investigate the suspected duplicate rule, compare cohorts at equal claim maturity, and validate source documentation before recommending a correction. Exposure is not confirmed savings, revenue recovery or net loss.

The parameterized [drilldown SQL](denial_detail.sql) makes the same filtered row selection in SQLite. `python validate.py` checks both the all-claims and March example dollar totals; `node analytics.test.js` checks the browser's filtering logic, including the no-match selection.

For a Power BI Desktop recreation, add a table with claim_id, service_date, payer, service_type, denial_reason and billed_amount. Apply a visual-level filter for status = Denied. Create a reason slicer and use **Format → Edit interactions** to let that slicer filter only the detail table, not the headline measures or charts. Month and payer slicers should still affect both. The actual Power BI report has not been run in Desktop.

## Data quality and source-to-report reconciliation

Before publishing KPIs, run the independent read-only [quality audit](quality_audit.py). It stages the CSV in SQLite, validates dates and whole-dollar fields, and uses [SQL exception rules](quality_checks.sql) to flag missing fields, duplicate IDs, invalid amounts/statuses, and denial/payment inconsistencies. It returns a JSON exception list by one-based data row number, with affected claim IDs, rule counts, and a reconciliation of source, accepted and quarantined rows.

```bash
python quality_audit.py                    # audit the clean fictional dataset
python quality_audit.py --demo-dirty       # intentionally fails (exit code 1)
python -m unittest -v test_quality_audit   # regression tests
```

The demo creates defects in memory rather than modifying the dashboard CSV: duplicate C001, remove C002's payer, overpay C003 and remove C007's denial reason. "Duplicate submission" is a business denial reason and is not itself a duplicate database key. The audit quarantines both rows in a duplicated ID group until a source owner resolves the conflict. Multiple failures can affect one row, so rule counts are not interchangeable with rejected row counts.

| Result | Clean CSV | Deliberately dirty demo |
|---|---:|---:|
| Source rows | 120 | 121 |
| Distinct nonblank claim IDs | 120 | 120 |
| Duplicate ID groups | 0 | 1 |
| Accepted rows | 120 | 116 |
| Quarantined rows | 0 | 5 |
| Source billed (parseable USD) | $40,800 | $40,980 |
| Accepted billed (parseable USD) | $40,800 | $39,780 |
| Quarantined billed (parseable USD) | $0 | $1,200 |
| Source paid (parseable USD) | $22,727 | $22,786 |
| Accepted paid (parseable USD) | $22,727 | $22,227 |
| Quarantined paid (parseable USD) | $0 | $559 |
| Gate | PASS | FAIL |

The reconciliation verifies source = accepted + quarantined for row counts, parseable dollars and unparseable-amount counts, then checks accepted Python totals against SQL. Malformed amounts are counted separately; they are not estimated or silently cast to zero. A balanced reconciliation is necessary, but it cannot prove accuracy: a bad source can still balance. Any exception fails the gate, so a downstream refresh should be held for review even if totals reconcile. The example is an AI-assisted practice workflow for synthetic data, not a production quality policy.

### Reporting quality gate

The public browser dashboard now validates its loaded CSV before revealing any KPI or enabling filters. It rejects impossible calendar dates, missing or non-whole-dollar amounts, duplicate IDs, empty snapshots, and the same core status rules as the Python example. The badge reflects only this lightweight browser validation; use the separate Python/SQLite audit for detailed exception counts and dollar reconciliation. The browser uses the included simple unquoted CSV format, not a general-purpose CSV parser.

```bash
node analytics.test.js       # parser and existing KPI/drilldown regressions
node dashboard.test.js       # simulated DOM: failed load keeps report hidden
```

For interviews: the deliberately dirty example still reconciles, but five rows are quarantined. A balanced total does not make the source clean; the data quality gate fails and a reporting refresh should be withheld.

## SQL window functions: denial exposure Pareto

A Pareto chart ranks categories by dollar exposure and shows their cumulative share. This AI-assisted extension uses [denial_pareto.sql](denial_pareto.sql) and the quality-gated [Python runner](denial_pareto.py) to prioritize fictional denial reasons for investigation. It uses `DENSE_RANK`, `SUM OVER` and a cumulative window frame; the optional month and payer filters apply **before** the totals and ranks are calculated.

```bash
python denial_pareto.py
python denial_pareto.py --month 2026-02
python denial_pareto.py --month 2026-03 --payer Commercial
python -m unittest -v test_denial_pareto
```

The 80% threshold is a prioritization heuristic, not a proven 80/20 pattern. Include all reasons in the rank that crosses the threshold; if reasons tie in exposure, they get the same rank and cumulative share, so neither is arbitrarily excluded. The decision uses unrounded dollars rather than the displayed percentage. A cohort with no denied claims returns no rows.

February is a useful example: eight denied claims with $2,745 billed exposure. Every reason has two denied claims, but dollar exposure varies substantially.

| Reason | Denied billed | Cumulative share | Investigate first? |
|---|---:|---:|---|
| Missing authorization | $1,140 | 41.53% | Yes |
| Coding error | $850 | 72.50% | Yes |
| Duplicate submission | $485 | 90.16% | Yes |
| Eligibility | $270 | 100.00% | No |

The first three reasons account for $2,475 of February exposure. Across all three months, the top three account for only 79.41%, so the 80% rule selects all four categories. This is an honest result, not evidence that the method finds a small set every time. The CLI independently reconciles the filtered counts and dollars to the validated source; the tests also cover a tie crossing the cutoff, exactly 80%, an empty cohort, and a rejected dirty source.

### Power BI practice: fixed-cohort Pareto chart

[View the mobile-friendly Pareto comparison](https://trivikrampeddiraju-hub.github.io/projects/claims-analytics/pareto.html) or [download the pre-generated February CSV](https://trivikrampeddiraju-hub.github.io/projects/claims-analytics/february_pareto.csv). Both outputs are generated by `python build_pareto_page.py`; run `python build_pareto_page.py --check` to verify they are current.

Alternatively, export the February results for a simple combo chart in Power BI Desktop:

```bash
python denial_pareto.py --month 2026-02 --csv > february_pareto.csv
```

Import the CSV as a separate table. Set monetary columns to whole numbers and cumulative_exposure_pct to decimal number (already on a 0–100 scale, so do not apply percentage formatting). Create a line and clustered column chart with denial_reason as the X-axis, denied_billed as column values and cumulative_exposure_pct as the line on a 0–100 secondary axis. Sort reasons by denied_billed descending. Add a table with exposure_rank and investigate_first so the priority is explicit, and optionally an 80 reference line if the chosen visual supports it.

This is a **fixed February snapshot**, not a responsive DAX calculation. Do not combine exported cohorts or add filters that change the category population without recalculating the window; repeated total columns must not be summed. Use the runner to export another month or payer cohort. The export is tested in Python; the Power BI chart instructions have not been executed in Desktop.

For practice: if an analyst says the top three reasons always represent 80% of exposure, use both the all-month and February reports to challenge that claim. These dollars are billed exposure, not proven recoveries or savings.
