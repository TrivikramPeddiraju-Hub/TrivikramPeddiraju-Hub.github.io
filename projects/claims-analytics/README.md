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

## Next step

Extend the demo with claim-level drillthrough and a data quality view once the basic measures are understood.
