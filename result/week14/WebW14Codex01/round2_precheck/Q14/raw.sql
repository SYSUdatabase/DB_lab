WITH Latest AS (
    SELECT d.product_id, o.order_id, o.paid_at,
           ROW_NUMBER() OVER (PARTITION BY d.product_id
               ORDER BY o.paid_at DESC, o.order_id DESC) AS position
    FROM w14.Orders AS o
    JOIN w14.OrderDetails AS d ON d.order_id = o.order_id
    WHERE o.paid_at >= '20260701' AND o.paid_at < '20260901'
      AND o.status IN ('paid', 'refunded', 'partially_refunded')
)
SELECT product_id, order_id, paid_at
FROM Latest
WHERE position = 1
ORDER BY product_id;