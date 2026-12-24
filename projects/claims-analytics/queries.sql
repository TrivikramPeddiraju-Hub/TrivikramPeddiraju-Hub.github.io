-- Claims analytics lab | SQLite
-- Run validate.py to load claims.csv and execute this query file.
-- One row per claim. Status is the current outcome, not an event history.
-- Pending claims are excluded from the denial-rate denominator.

-- Report KPIs (rates as percentages. NULL means denominator is zero).
SELECT
    COUNT(*) AS total_claims,
    SUM(CASE WHEN status = 'Denied' THEN 1 ELSE 0 END) AS denied_claims,
    SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending_claims,
    ROUND(100.0 * SUM(CASE WHEN status = 'Denied' THEN 1 ELSE 0 END) /
          NULLIF(SUM(CASE WHEN status IN ('Paid', 'Denied') THEN 1 ELSE 0 END), 0), 2) AS denial_rate_pct,
    SUM(billed_amount) AS total_billed,
    SUM(paid_amount) AS total_paid,
    SUM(CASE WHEN status = 'Denied' THEN billed_amount ELSE 0 END) AS denied_billed,
    ROUND(100.0 * SUM(paid_amount) / NULLIF(SUM(billed_amount), 0), 2) AS paid_to_billed_pct
FROM claims;

-- Monthly denial rate and dollar exposure by service month.
SELECT SUBSTR(service_date, 1, 7) AS service_month,
       COUNT(*) AS claims,
       SUM(CASE WHEN status = 'Denied' THEN 1 ELSE 0 END) AS denied,
       SUM(CASE WHEN status = 'Pending' THEN 1 ELSE 0 END) AS pending,
       ROUND(100.0 * SUM(CASE WHEN status = 'Denied' THEN 1 ELSE 0 END) /
             NULLIF(SUM(CASE WHEN status IN ('Paid', 'Denied') THEN 1 ELSE 0 END), 0), 2) AS denial_rate_pct,
       SUM(CASE WHEN status = 'Denied' THEN billed_amount ELSE 0 END) AS denied_billed
FROM claims
GROUP BY service_month
ORDER BY service_month;

-- Compare payers: don't rank by count alone, because volume differs.
SELECT payer, COUNT(*) AS claims,
       SUM(CASE WHEN status = 'Denied' THEN 1 ELSE 0 END) AS denied,
       ROUND(100.0 * SUM(CASE WHEN status = 'Denied' THEN 1 ELSE 0 END) /
             NULLIF(SUM(CASE WHEN status IN ('Paid', 'Denied') THEN 1 ELSE 0 END), 0), 2) AS denial_rate_pct,
       SUM(CASE WHEN status = 'Denied' THEN billed_amount ELSE 0 END) AS denied_billed
FROM claims
GROUP BY payer
ORDER BY denial_rate_pct DESC, payer;

-- Which denial reasons account for the most billed dollars?
SELECT denial_reason, COUNT(*) AS denied_claims, SUM(billed_amount) AS denied_billed
FROM claims
WHERE status = 'Denied'
GROUP BY denial_reason
ORDER BY denied_billed DESC, denial_reason;

-- Quality gate: each check must report zero.
SELECT 'duplicate_claim_ids' AS check_name, COUNT(*) - COUNT(DISTINCT claim_id) AS failures FROM claims
UNION ALL
SELECT 'invalid_amount_or_status', COUNT(*) FROM claims
WHERE billed_amount <= 0 OR paid_amount < 0 OR paid_amount > billed_amount
   OR status NOT IN ('Paid', 'Denied', 'Pending')
   OR (status <> 'Paid' AND paid_amount <> 0)
   OR (status = 'Paid' AND paid_amount = 0)
UNION ALL
SELECT 'denial_reason_mismatch', COUNT(*) FROM claims
WHERE (status = 'Denied' AND COALESCE(denial_reason, '') = '')
   OR (status <> 'Denied' AND COALESCE(denial_reason, '') <> '');
