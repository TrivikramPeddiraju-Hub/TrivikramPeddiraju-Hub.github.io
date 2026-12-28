-- Input table raw_events(event_id, cohort, journey_id, event_type, event_minute).
-- The loader rejects conflicting duplicate IDs before this query runs.
WITH events AS (
  SELECT DISTINCT event_id, cohort, journey_id, event_type, event_minute
  FROM raw_events
),
journeys AS (
  SELECT cohort, journey_id,
    MAX(event_type = 'view') AS viewed,
    MAX(event_type = 'start') AS started,
    MAX(event_type = 'submit') AS submitted
  FROM events GROUP BY cohort, journey_id
),
flags AS (
  SELECT j.*,
    EXISTS (
      SELECT 1 FROM events s
      JOIN events v ON v.cohort=s.cohort AND v.journey_id=s.journey_id
         AND v.event_type='view' AND v.event_minute < s.event_minute
      WHERE s.cohort=j.cohort AND s.journey_id=j.journey_id AND s.event_type='start'
    ) AS ordered_start,
    EXISTS (
      SELECT 1 FROM events t
      JOIN events s ON s.cohort=t.cohort AND s.journey_id=t.journey_id
         AND s.event_type='start' AND s.event_minute < t.event_minute
      JOIN events v ON v.cohort=s.cohort AND v.journey_id=s.journey_id
         AND v.event_type='view' AND v.event_minute < s.event_minute
      WHERE t.cohort=j.cohort AND t.journey_id=j.journey_id AND t.event_type='submit'
    ) AS ordered_submit,
    EXISTS (
      SELECT 1 FROM events t WHERE t.cohort=j.cohort AND t.journey_id=j.journey_id
        AND t.event_type='submit' AND NOT EXISTS (
          SELECT 1 FROM events s WHERE s.cohort=t.cohort AND s.journey_id=t.journey_id
            AND s.event_type='start' AND s.event_minute < t.event_minute
        )
    ) AS unpaired_submit
  FROM journeys j
)
SELECT cohort, COUNT(*) AS journeys, SUM(viewed) AS views,
  SUM(started) AS observed_starts, SUM(submitted) AS observed_submits,
  SUM(viewed AND started) AS started_among_viewed,
  SUM(viewed AND submitted) AS submitted_among_viewed,
  SUM(ordered_start) AS ordered_starts, SUM(ordered_submit) AS ordered_submits,
  SUM(unpaired_submit) AS unpaired_submit_journeys,
  SUM(NOT viewed AND (started OR submitted)) AS journeys_missing_view
FROM flags
GROUP BY cohort ORDER BY cohort;
