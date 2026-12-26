-- Exceptions for a typed staging table. One output row per failed rule per record.
-- All members of duplicate ID groups are quarantined; never silently pick a winner.
WITH duplicate_ids AS (
    SELECT claim_id FROM staging
    WHERE claim_id <> ''
    GROUP BY claim_id HAVING COUNT(*) > 1
),
exceptions AS (
    SELECT row_number, claim_id, 'DUPLICATE_ID' AS rule
    FROM staging WHERE claim_id IN (SELECT claim_id FROM duplicate_ids)
    UNION ALL
    SELECT row_number, claim_id, 'MISSING_REQUIRED' FROM staging
    WHERE claim_id = '' OR service_date = '' OR payer = '' OR service_type = ''
    UNION ALL
    SELECT row_number, claim_id, 'INVALID_DATE' FROM staging
    WHERE service_date <> '' AND date_valid = 0
    UNION ALL
    SELECT row_number, claim_id, 'INVALID_STATUS' FROM staging
    WHERE status NOT IN ('Paid', 'Denied', 'Pending')
    UNION ALL
    SELECT row_number, claim_id, 'INVALID_AMOUNT' FROM staging
    WHERE billed_amount IS NULL OR paid_amount IS NULL
       OR billed_amount <= 0 OR paid_amount < 0 OR paid_amount > billed_amount
    UNION ALL
    SELECT row_number, claim_id, 'PAYMENT_STATUS_MISMATCH' FROM staging
    WHERE (status = 'Paid' AND paid_amount = 0)
       OR (status IN ('Denied', 'Pending') AND paid_amount <> 0)
    UNION ALL
    SELECT row_number, claim_id, 'DENIAL_REASON_MISMATCH' FROM staging
    WHERE (status = 'Denied' AND denial_reason = '')
       OR (status IN ('Paid', 'Pending') AND denial_reason <> '')
)
SELECT row_number, claim_id, rule FROM exceptions
ORDER BY row_number, rule;
