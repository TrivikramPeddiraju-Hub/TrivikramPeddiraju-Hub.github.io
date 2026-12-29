-- Compare distinct submitted journeys, not raw events or transaction counts.
-- Equivalent to a full outer join with portable SQLite UNION + LEFT JOIN.
WITH client AS (
  SELECT DISTINCT cohort, journey_id
  FROM raw_events WHERE event_type='submit'
),
server AS (
  SELECT DISTINCT cohort, journey_id FROM server_receipts
),
journey_keys AS (
  SELECT cohort, journey_id FROM client
  UNION
  SELECT cohort, journey_id FROM server
)
SELECT k.cohort, k.journey_id,
       CASE WHEN c.journey_id IS NOT NULL THEN 1 ELSE 0 END AS client_submit,
       CASE WHEN s.journey_id IS NOT NULL THEN 1 ELSE 0 END AS server_receipt,
       CASE WHEN c.journey_id IS NOT NULL AND s.journey_id IS NOT NULL THEN 'Matched'
            WHEN c.journey_id IS NOT NULL THEN 'Client only'
            ELSE 'Server only' END AS match_status
FROM journey_keys k
LEFT JOIN client c ON k.cohort=c.cohort AND k.journey_id=c.journey_id
LEFT JOIN server s ON k.cohort=s.cohort AND k.journey_id=s.journey_id
ORDER BY k.cohort, k.journey_id;
