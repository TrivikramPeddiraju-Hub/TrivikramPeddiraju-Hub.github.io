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
python -m unittest -v test_funnel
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

The recorded start rate falls by about 33 percentage points, while recorded submission rate is unchanged. Comparison journey C03 has a submit without an earlier recorded start. Do not infer a causal drop or estimate missing starts from these records. Investigate client tracking and join independent server-side receipts by journey, compare event coverage by release/device, then work with engineering to validate event definitions. No server receipts are provided in this synthetic example, so event delivery failure is a hypothesis, not a confirmed cause.

This deliberately tiny fixture is not an experiment, statistical significance test, or measurement of a real website.
