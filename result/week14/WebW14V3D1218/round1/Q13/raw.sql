WITH ProductSales AS (
    SELECT p.model_provider AS provider, p.product_id, p.name,
           SUM(CAST(d.quantity AS bigint)) AS sold_quantity
    FROM w14.Orders AS o
    INNER JOIN w14.OrderDetails AS d ON d.order_id = o.order_id
    INNER JOIN w14.Products AS p ON p.product_id = d.product_id
    WHERE o.status IN ('paid', 'refunded', 'partially_refunded')
      AND o.paid_at >= '20260703'
      AND o.paid_at < '20260704'
    GROUP BY p.model_provider, p.product_id, p.name
),
RankedSales AS (
    SELECT provider, product_id, name, sold_quantity,
           DENSE_RANK() OVER (PARTITION BY provider ORDER BY sold_quantity DESC) AS sales_rank
    FROM ProductSales
)
SELECT provider, product_id, name, sold_quantity
FROM RankedSales
WHERE sales_rank = 1
ORDER BY provider ASC, product_id ASC;