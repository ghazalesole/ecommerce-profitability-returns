-- Parent order date is authoritative. Keep a flag for the complete-month period.
-- Sale price and cost are left unrounded until the final CSV projection.
CREATE TABLE item_fact AS
SELECT l.id, l.order_id, l.user_id, o.created_at AS ordered_at,
       substr(o.created_at, 1, 7) AS month, p.category, l.status,
       l.sale_price, i.cost, l.delivered_at, l.returned_at,
       substr(o.created_at, 1, 10) BETWEEN cfg.start AND cfg.end AS in_period
FROM order_items l
JOIN orders o USING (order_id)
JOIN inventory_items i ON i.id = l.inventory_item_id
JOIN products p ON p.id = l.product_id
CROSS JOIN config cfg;

CREATE UNIQUE INDEX one_line ON item_fact(id);

CREATE VIEW items AS
SELECT *, status = 'Complete' AS kept, status = 'Returned' AS sent_back,
       status IN ('Processing', 'Shipped') AS pipeline
FROM item_fact WHERE in_period;
