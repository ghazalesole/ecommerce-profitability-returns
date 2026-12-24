-- Fixed follow-up at item grain. All timestamps normalized to UTC by the loader.
-- Late returns remain in the denominator. Invalid chronology cannot define an outcome.
CREATE TABLE followup AS
WITH cutoff AS (
    SELECT i.*, date(cfg.as_of, '+1 day') AS stop,
           date(substr(delivered_at, 1, 10), '+' || cfg.window_days || ' days')
           || substr(delivered_at, 11) AS deadline
    FROM items i CROSS JOIN config cfg
)
SELECT category, sale_price - cost AS potential_profit,
       CASE
           WHEN NOT (kept OR sent_back) THEN 'Outside delivered statuses'
           WHEN delivered_at IS NULL OR delivered_at < ordered_at THEN 'Invalid delivery'
           WHEN deadline >= stop THEN 'Follow-up incomplete'
           WHEN kept AND returned_at IS NOT NULL THEN 'Unexpected return timestamp'
           WHEN sent_back AND (returned_at IS NULL OR returned_at < delivered_at OR returned_at >= stop)
               THEN 'Invalid return timestamp'
           ELSE 'Eligible'
       END AS reason,
       CASE WHEN sent_back AND returned_at <= deadline THEN 1 ELSE 0 END AS in_window
FROM cutoff;

CREATE VIEW maturity_audit AS
SELECT reason, COUNT(*) AS items FROM followup GROUP BY reason ORDER BY reason;

-- Comparison group always excludes the category being evaluated.
CREATE VIEW mature_returns AS
WITH counts AS (
    SELECT category, SUM(reason = 'Eligible') AS eligible_items,
           SUM((reason = 'Eligible') * in_window) AS returned_within_window,
           SUM((reason = 'Eligible') * in_window * potential_profit) AS return_exposure
    FROM followup GROUP BY category
), comparison AS (
    SELECT *, SUM(eligible_items) OVER () - eligible_items AS rest_n,
           SUM(returned_within_window) OVER () - returned_within_window AS rest_returns
    FROM counts
), rates AS (
    SELECT *, 1.0 * returned_within_window / NULLIF(eligible_items, 0) AS return_rate,
           1.0 * rest_returns / NULLIF(rest_n, 0) AS rest_rate
    FROM comparison
)
SELECT category, eligible_items, returned_within_window, return_rate, rest_rate,
       return_rate - rest_rate AS rate_gap, return_exposure,
       CASE WHEN MIN(eligible_items, rest_n) < 100 THEN 'Too few items'
            WHEN ROUND(return_rate - rest_rate, 10) >= 0.02 THEN 'Review'
            ELSE 'Monitor' END AS screen
FROM rates ORDER BY return_exposure DESC, category;
