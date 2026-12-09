SELECT 
  p.product_id,
  p.name,
  SUM(od.quantity) AS total_quantity,
  SUM(od.subtotal) AS total_subtotal
FROM w14.Products p
JOIN w14.OrderDetails od ON p.product_id = od.product_id
JOIN w14.Orders o ON od.order_id = o.order_id
WHERE o.paid_at >= '2026-07-01 00:00:00'
  AND o.paid_at < '2026-09-01 00:00:00'
  AND o.status IN ('paid', 'refunded', 'partially_refunded')
GROUP BY p.product_id, p.name
ORDER BY p.product_id ASC