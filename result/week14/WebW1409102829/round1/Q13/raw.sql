SELECT 
    p.model_provider AS provider,
    p.product_id AS product_id,
    p.name AS name,
    SUM(od.quantity) AS total_quantity
FROM w14.Orders o
JOIN w14.OrderDetails od ON o.order_id = od.order_id
JOIN w14.Products p ON od.product_id = p.product_id
WHERE o.status IN ('paid', 'partially_refunded', 'refunded')
  AND o.paid_at >= '2026-07-03 00:00:00'
  AND o.paid_at < '2026-07-04 00:00:00'
GROUP BY p.model_provider, p.product_id, p.name
ORDER BY p.model_provider ASC, p.product_id ASC
