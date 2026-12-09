WITH Totals AS (
    SELECT d.product_id, SUM(CONVERT(bigint, d.quantity)) AS units,
           SUM(d.subtotal) AS gross_amount
    FROM w14.OrderDetails AS d
    JOIN w14.Orders AS o ON d.order_id = o.order_id
    WHERE o.paid_at >= '20260701' AND o.paid_at < '20260901'
      AND o.status IN ('paid', 'refunded', 'partially_refunded')
    GROUP BY d.product_id
)
SELECT t.product_id, p.name, t.units, t.gross_amount
FROM Totals AS t JOIN w14.Products AS p ON p.product_id = t.product_id
ORDER BY t.product_id;