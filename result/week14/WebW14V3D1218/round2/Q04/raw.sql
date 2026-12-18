SELECT order_id, created_at
FROM w14.Orders
WHERE status = 'pending'
  AND created_at >= '20260701'
  AND created_at < '20260901'
ORDER BY created_at ASC, order_id ASC;