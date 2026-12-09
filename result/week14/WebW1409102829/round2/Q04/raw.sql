SELECT TOP (1) 
  o.order_id,
  o.created_at
FROM w14.Orders o
WHERE o.status = 'pending'
  AND o.created_at >= '2026-07-01 00:00:00'
  AND o.created_at < '2026-09-01 00:00:00'
ORDER BY o.created_at ASC, o.order_id ASC