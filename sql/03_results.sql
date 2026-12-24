-- One portfolio, one denominator policy. All statuses contribute to ordered value.
CREATE VIEW overview AS
WITH totals AS (
    SELECT COUNT(DISTINCT CASE WHEN kept THEN order_id END) AS completed_orders,
           COUNT(DISTINCT CASE WHEN kept THEN user_id END) AS completed_customers,
           SUM(kept) AS completed_items, SUM(kept * sale_price) AS sales,
           SUM(kept * cost) AS cost, SUM(sale_price) AS ordered_value,
           SUM(sent_back * sale_price) AS returned_value,
           SUM(sent_back * (sale_price - cost)) AS return_exposure,
           1.0 * SUM(sent_back) / NULLIF(SUM(sent_back + kept), 0) AS item_return_rate,
           AVG(status = 'Cancelled') AS cancellation_rate,
           SUM(pipeline) AS pipeline_items, SUM(pipeline * sale_price) AS pipeline_value
    FROM items
)
SELECT completed_orders, completed_customers, completed_items, sales, cost,
       sales - cost AS gross_profit, (sales - cost) / NULLIF(sales, 0) AS gross_margin,
       sales / NULLIF(completed_orders, 0) AS aov, ordered_value, returned_value,
       return_exposure, item_return_rate,
       returned_value / NULLIF(sales + returned_value, 0) AS value_return_rate,
       cancellation_rate, pipeline_items, pipeline_value
FROM totals;

CREATE VIEW status AS
SELECT status, COUNT(*) AS items, SUM(sale_price) AS merchandise_value
FROM items GROUP BY status ORDER BY merchandise_value DESC, status;

CREATE VIEW category AS
WITH by_category AS (
    SELECT category, SUM(kept) AS completed_items,
           SUM(kept * sale_price) AS sales, SUM(kept * cost) AS cost,
           SUM(sent_back) AS returned_items,
           SUM(sent_back * sale_price) AS returned_value,
           SUM(sent_back * (sale_price - cost)) AS return_exposure
    FROM items GROUP BY category
)
SELECT category, completed_items, sales, cost, sales - cost AS gross_profit,
       (sales - cost) / NULLIF(sales, 0) AS gross_margin,
       (sales - cost) / NULLIF(SUM(sales - cost) OVER (), 0) AS profit_share,
       returned_items, returned_value, return_exposure,
       return_exposure / NULLIF(SUM(return_exposure) OVER (), 0) AS exposure_share,
       1.0 * returned_items / NULLIF(completed_items + returned_items, 0) AS item_return_rate,
       returned_value / NULLIF(sales + returned_value, 0) AS value_return_rate
FROM by_category ORDER BY gross_profit DESC, category;

-- Dense months keep a missing month from shifting a year-over-year comparison.
-- Unknown months stay blank. An observed month with no completions has sales of zero.
CREATE TABLE periods AS
WITH RECURSIVE calendar(day, last_day) AS (
    SELECT start, end FROM config
    UNION ALL
    SELECT date(day, '+1 month'), last_day FROM calendar
    WHERE date(day, '+1 month') <= last_day
), actual AS (
    SELECT month, COUNT(DISTINCT CASE WHEN kept THEN order_id END) AS completed_orders,
           SUM(kept) AS completed_items, SUM(kept * sale_price) AS sales, SUM(kept * cost) AS cost
    FROM items GROUP BY month
)
SELECT substr(day, 1, 7) AS month, completed_orders, completed_items, sales, cost,
       sales - cost AS gross_profit
FROM calendar LEFT JOIN actual ON actual.month = substr(day, 1, 7);

CREATE VIEW monthly AS
WITH trend AS (
    SELECT *,
        LAG(sales) OVER (ORDER BY month) AS prior_month,
        LAG(sales, 12) OVER (ORDER BY month) AS prior_sales,
        LAG(gross_profit, 12) OVER (ORDER BY month) AS prior_profit
    FROM periods
)
SELECT month, completed_orders, completed_items, sales, cost, gross_profit,
       gross_profit / NULLIF(sales, 0) AS gross_margin, sales / NULLIF(completed_orders, 0) AS aov,
       sales / NULLIF(prior_month, 0) - 1 AS sales_mom,
       sales / NULLIF(prior_sales, 0) - 1 AS sales_yoy,
       CASE WHEN prior_profit > 0 THEN gross_profit / prior_profit - 1 END AS profit_yoy
FROM trend ORDER BY month;
