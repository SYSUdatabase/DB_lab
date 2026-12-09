SELECT 
  CAST(paid_at AS DATE) AS payment_date,
  COUNT(DISTINCT o.order_id) AS order_count
FROM w14.Orders o
JOIN w14.OrderDetails od ON o.order_id = od.order_id
WHERE o.paid_at >= '2026-07-01' AND o.paid_at < '2026-09-01'
  AND o.status IN ('paid', 'refunded', 'partially_refunded')
GROUP BY CAST(paid_at AS DATE)
ORDER BY payment_date ASC