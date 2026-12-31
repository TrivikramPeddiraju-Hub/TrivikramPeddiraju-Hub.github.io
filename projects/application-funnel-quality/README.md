# Application funnel quality | SQL product analytics

[Open the mobile-friendly case study](https://trivikrampeddiraju-hub.github.io/projects/application-funnel-quality/)

Independent, AI-assisted practice assignment using entirely synthetic event records. No actual applications, user data, company logs or tracking integrations.

## Question

Recorded application starts decreased. Did fewer people start, or could the instrumentation be incomplete? Before interpreting the drop, check the event sequence and compare submissions.

## Dataset and grain

`events.csv` contains 25 rows across two illustrative cohorts of six fictional visitor/listing journeys each. Columns: event_id (retry key), cohort, journey_id (unique to a cohort), event_type (view/start/submit), event_minute (relative integer minutes, not real timestamps). One exact retry is intentionally included.

`run_analysis.py` rejects conflicting payloads sharing an event ID and inconsistent journey cohort assignments before SQL. Exactly repeated events are de-duplicated in SQL. Distinct events of the same type within a journey still count only once in the observed journey metrics.

`funnel.sql` uses CTEs, conditional aggregation, and sequence-aware joins. Observed starts/submissions count journeys that contain the corresponding event, regardless of ordering. Percentages shown on the page are among viewed journeys. A strict funnel requires a view before a start before a submit, with strictly increasing minutes. A submit lacking an earlier start is an instrumentation warning; it may also have another legitimate explanation, such as alternative pathways. Missing views are tracked separately. For multiple submits on one journey, any unpaired submit flags that journey once.

## Reproduce

Requires Python 3 and SQLite (standard library). From this folder:

```bash
python run_analysis.py
python run_analysis.py --write-report
python -m unittest -v test_funnel test_receipts
```

The generated static HTML uses the SQL results, and the test verifies the committed page exactly matches a fresh run. No network dependencies. The browser page is a static SQL case study, not a Power BI report.

## Expected result

| Journey metric | Baseline | Comparison |
|---|---:|---:|
| Viewed | 6 | 6 |
| Observed starts | 4 | 2 |
| Observed submissions | 3 | 3 |
| Complete ordered journeys | 3 | 2 |
| Journeys with submit without earlier start | 0 | 1 |
| Recorded start rate among views | 67% | 33% |
| Recorded submit rate among views | 50% | 50% |

25 raw events, 24 unique IDs, one exact retry removed.

## Interpretation

The recorded start rate falls by about 33 percentage points, while recorded submission rate is unchanged. Comparison journey C03 has a submit without an earlier recorded start. Do not infer a causal drop or estimate missing starts from these records. Investigate client tracking and join independent server-side receipts by journey, compare event coverage by release/device, then work with engineering to validate event definitions. The second synthetic source below illustrates that check; event delivery failure remains a hypothesis rather than a diagnosed cause.

This deliberately tiny fixture is not an experiment, statistical significance test, or measurement of a real website.

## Independent source reconciliation

The fictional `server_receipts.csv` represents a separate extract of successful server-side submission receipts, one per receipt ID. `receipt_reconciliation.sql` combines distinct client submit and server receipt journey keys using a union and two left joins (a portable full-outer-join pattern). It returns the matching status for each journey without dropping unmatched rows. The Python wrapper rejects conflicting receipt IDs and cohort assignments, removes exact retries, and cross-checks the SQL totals against independent Python key sets.

| Metric (distinct journeys) | Baseline | Comparison |
|---|---:|---:|
| Client submits | 3 | 3 |
| Server receipts | 3 | 3 |
| Matched | 3 | 2 |
| Client only | 0 | 1 |
| Server only | 0 | 1 |
| Net count difference | 0 | 0 |
| Unmatched journeys | 0 | 2 |

C02 appears in the client log but lacks a server receipt; C04 has a server receipt but no recorded client submit. Both cohorts have equal source counts, yet the comparison cohort has two discrepancies. The C03 receipt matches its client submit but the earlier start event is still absent. Do not invent a start or label a missing receipt as a failed application without confirming completeness, matching windows and event semantics. In production, validate the time window and late-arriving data, correlate transaction IDs if multiple submissions per journey matter, and compare independently extracted records. This demo compares journey presence, not the number of receipts or transactions.

The generated [browser report](https://trivikrampeddiraju-hub.github.io/projects/application-funnel-quality/#receipt-check) shows the reconciliation alongside the original funnel. All sources are synthetic and deliberately tiny.

## Optional AI practice: summary verification

[Open the AI Summary Quality Check worksheet](https://trivikrampeddiraju-hub.github.io/projects/application-funnel-quality/ai-summary-check.html). It compares a plain prompt with an explicit prompt on the same fictional client and server lists, then reveals a reference answer generated from the SQL reconciliation. Score each response out of four using the sheet. Model outputs and learner scores are not part of the repository, and the worksheet makes no AI API calls.

To regenerate and test the exercise from the source fixtures:

```bash
python build_ai_worksheet.py
python run_analysis.py --write-report
python -m unittest -v test_funnel test_receipts test_ai_worksheet
```
