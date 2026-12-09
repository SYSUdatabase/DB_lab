SELECT 
  p.product_id,
  o.order_id,
  o.paid_at
FROM (
  SELECT 
    p.product_id,
    o.order_id,
    o.paid_at,
    ROW_NUMBER() OVER (PARTITION BY p.product_id ORDER BY o.paid_at DESC, o.order_id DESC) AS rn
  FROM w14.Products p
  INNER JOIN w14.Orders o ON p.product_id = o.product_id
  WHERE o.status IN ('paid', 'refunded', 'partially_refunded')
    AND o.paid_at >= '2026-07-01 00:00:00'
    AND o.paid_at < '2026-09-01 00:00:00'
) AS ranked_orders
WHERE rn = 1
ORDER BY product_id ASC