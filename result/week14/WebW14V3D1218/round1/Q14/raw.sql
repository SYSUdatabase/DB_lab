WITH RankedPayments AS (
    SELECT d.product_id, o.order_id, o.paid_at,
           ROW_NUMBER() OVER (
               PARTITION BY d.product_id
               ORDER BY o.paid_at DESC, o.order_id DESC
           ) AS payment_rank
    FROM w14.OrderDetails AS d
    INNER JOIN w14.Orders AS o ON o.order_id = d.order_id
    WHERE o.status IN ('paid', 'refunded', 'partially_refunded')
      AND o.paid_at >= '20260701'
      AND o.paid_at < '20260901'
)
SELECT product_id, order_id, paid_at
FROM RankedPayments
WHERE payment_rank = 1
ORDER BY product_id ASC;