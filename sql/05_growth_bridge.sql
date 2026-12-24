-- Sequential substitution, same month one year apart. Hold downstream terms
-- at prior-year levels, first replace orders, then basket size, then unit economics.
CREATE VIEW growth_bridge AS
WITH unit_metrics AS (
    SELECT month, completed_orders AS n, completed_items AS units, sales, gross_profit,
           1.0 * completed_items / completed_orders AS basket,
           sales / completed_items AS unit_price, cost / completed_items AS unit_cost
    FROM periods WHERE completed_orders > 0
)
SELECT b.month, a.month AS prior_month, b.sales - a.sales AS sales_change,
       (b.n - a.n) * a.basket * a.unit_price AS order_effect,
       b.n * (b.basket - a.basket) * a.unit_price AS basket_effect,
       b.units * (b.unit_price - a.unit_price) AS price_mix_effect,
       b.gross_profit - a.gross_profit AS profit_change,
       (b.units - a.units) * (a.unit_price - a.unit_cost) AS unit_volume_effect,
       -b.units * (b.unit_cost - a.unit_cost) AS cost_mix_effect
FROM unit_metrics a JOIN unit_metrics b
  ON b.month = strftime('%Y-%m', a.month || '-01', '+12 months')
ORDER BY b.month;
