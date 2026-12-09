SELECT o.order_id, o.created_at
FROM w14.Orders AS o
WHERE o.created_at >= '20260701' AND o.created_at < '20260901'
  AND o.status = 'pending'
ORDER BY o.created_at, o.order_id;