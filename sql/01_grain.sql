-- The loader enforces distinct non-null keys, valid dates, positive prices and costs.
-- These checks run before any reporting filter, including on boundary months.
CREATE VIEW validation AS
WITH actual AS (
    SELECT order_id, COUNT(*) AS n FROM order_items GROUP BY order_id
)
SELECT 'order quantities' AS check_name, COUNT(*) AS violations
FROM orders o LEFT JOIN actual a USING (order_id)
WHERE o.num_of_item <> COALESCE(a.n, 0)
UNION ALL
SELECT 'orphan item', COUNT(*)
FROM order_items l LEFT JOIN orders o USING (order_id)
WHERE o.order_id IS NULL
UNION ALL
SELECT 'order vs item status or customer', COUNT(*)
FROM order_items l JOIN orders o USING (order_id)
WHERE l.status <> o.status OR l.user_id <> o.user_id
UNION ALL
SELECT 'missing or inconsistent inventory unit', COUNT(*)
FROM order_items l LEFT JOIN inventory_items i ON i.id = l.inventory_item_id
WHERE i.id IS NULL OR i.product_id <> l.product_id
UNION ALL
SELECT 'missing product on inventory', COUNT(*)
FROM inventory_items i LEFT JOIN products p ON p.id = i.product_id
WHERE p.id IS NULL
UNION ALL
SELECT 'unexpected status', COUNT(*)
FROM order_items
WHERE status NOT IN ('Complete','Returned','Cancelled','Processing','Shipped');
