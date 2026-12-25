-- Claim-level drilldown. Month and payer define the reporting population.
-- Reason is intentionally a detail-only filter, not a denominator filter.
-- Bind each parameter to a text value or NULL to include all.
SELECT claim_id, service_date, payer, service_type, denial_reason, billed_amount
FROM claims
WHERE status = 'Denied'
  AND (:month IS NULL OR SUBSTR(service_date, 1, 7) = :month)
  AND (:payer IS NULL OR payer = :payer)
  AND (:reason IS NULL OR denial_reason = :reason)
ORDER BY billed_amount DESC, claim_id ASC;
