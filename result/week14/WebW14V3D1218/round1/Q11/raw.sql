SELECT p.product_id, p.name
FROM w14.Products AS p
WHERE p.status = 'active'
  AND NOT EXISTS (
      SELECT 1
      FROM w14.OrderDetails AS d
      INNER JOIN w14.Orders AS o ON o.order_id = d.order_id
      WHERE d.product_id = p.product_id
        AND o.status IN ('paid', 'refunded', 'partially_refunded')
        AND o.paid_at >= '20260701'
        AND o.paid_at < '20260901'
  )
ORDER BY p.product_id ASC;