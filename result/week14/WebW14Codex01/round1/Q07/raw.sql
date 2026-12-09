SELECT p.product_id, p.name,
       SUM(CAST(d.quantity AS bigint)) AS sold_quantity,
       SUM(d.subtotal) AS original_sales_amount
FROM w14.Orders AS o
INNER JOIN w14.OrderDetails AS d ON d.order_id = o.order_id
INNER JOIN w14.Products AS p ON p.product_id = d.product_id
WHERE o.status IN ('paid', 'refunded', 'partially_refunded')
  AND o.paid_at >= '20260701'
  AND o.paid_at < '20260901'
GROUP BY p.product_id, p.name
ORDER BY p.product_id ASC;