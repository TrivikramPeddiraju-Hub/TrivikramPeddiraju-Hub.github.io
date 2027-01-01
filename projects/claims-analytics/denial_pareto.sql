-- Denied billed-dollar Pareto, grouped by reason, for an optional service month/payer.
-- Pass NULL for an unfiltered dimension. The source must pass the quality gate.
WITH reason_totals AS (
    SELECT denial_reason,
           COUNT(*) AS denied_claims,
           SUM(billed_amount) AS denied_billed
    FROM claims
    WHERE status = 'Denied'
      AND (:month IS NULL OR SUBSTR(service_date, 1, 7) = :month)
      AND (:payer IS NULL OR payer = :payer)
    GROUP BY denial_reason
),
ranked AS (
    SELECT *,
           DENSE_RANK() OVER (ORDER BY denied_billed DESC) AS exposure_rank,
           SUM(denied_billed) OVER () AS total_denied_billed,
           SUM(denied_claims) OVER () AS total_denied_claims,
           SUM(denied_billed) OVER (PARTITION BY denied_billed) AS tied_group_billed,
           SUM(denied_billed) OVER (
               ORDER BY denied_billed DESC
               RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
           ) AS cumulative_billed
    FROM reason_totals
)
SELECT denial_reason, denied_claims, denied_billed, exposure_rank,
       total_denied_billed, total_denied_claims, cumulative_billed,
       ROUND(100.0 * denied_claims / NULLIF(total_denied_claims, 0), 2) AS claim_share_pct,
       ROUND(100.0 * denied_billed / NULLIF(total_denied_billed, 0), 2) AS exposure_share_pct,
       ROUND(100.0 * cumulative_billed / NULLIF(total_denied_billed, 0), 2) AS cumulative_exposure_pct,
       -- Include the rank group crossing 80%, but not groups after it.
       -- Tied reasons share the same cumulative total and priority.
       CASE WHEN 5 * (cumulative_billed - tied_group_billed) < 4 * total_denied_billed
            THEN 1 ELSE 0 END AS investigate_first
FROM ranked
ORDER BY exposure_rank, denial_reason;
