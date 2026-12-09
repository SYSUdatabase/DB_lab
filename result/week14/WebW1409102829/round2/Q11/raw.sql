SELECT 
  p.product_id,
  p.name
FROM 
  w14.Products p
  LEFT JOIN w14.Orders o ON p.product_id = o.product_id
  LEFT JOIN w14.OrderDetails od ON o.order_id = od.order_id AND od.product_id = p.product_id
WHERE 
  p.status = 'active'
  AND o.paid_at IS NULL
  AND o.created_at >= '2026-07-01 00:00:00'
  AND o.created_at < '2026-09-01 00:00:00'
  AND o.status IN ('paid', 'refunded', 'partially_refunded')
GROUP BY p.product_id, p.name
HAVING COUNT(od.detail_id) = 0
ORDER BY p.product_id ASC