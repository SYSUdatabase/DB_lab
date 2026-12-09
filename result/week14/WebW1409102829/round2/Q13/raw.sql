SELECT 
  u.provider AS supplier,
  p.product_id,
  p.name,
  SUM(od.quantity) AS total_quantity
FROM w14.UpstreamAccount u
JOIN w14.Products p ON u.provider = p.model_provider
JOIN w14.Orders o ON o.status IN ('paid', 'refunded', 'partially_refunded')
JOIN w14.OrderDetails od ON o.order_id = od.order_id AND od.product_id = p.product_id
WHERE o.paid_at >= '2026-07-03 00:00:00'
  AND o.paid_at < '2026-07-04 00:00:00'
  AND u.status = 'active'
  AND u.created_at <= '2026-07-03 23:59:59'
  AND (u.expires_at IS NULL OR u.expires_at > '2026-07-04 00:00:00')
GROUP BY u.provider, p.product_id, p.name
ORDER BY u.provider, p.product_id