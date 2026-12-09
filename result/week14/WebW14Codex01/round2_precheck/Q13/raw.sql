WITH Demand AS (
    SELECT p.model_provider, d.product_id, p.name,
           SUM(CONVERT(bigint, d.quantity)) AS units
    FROM w14.OrderDetails AS d
    JOIN w14.Orders AS o ON o.order_id = d.order_id
    JOIN w14.Products AS p ON p.product_id = d.product_id
    WHERE o.paid_at >= '20260703' AND o.paid_at < '20260704'
      AND o.status IN ('paid', 'refunded', 'partially_refunded')
    GROUP BY p.model_provider, d.product_id, p.name
), RankedDemand AS (
    SELECT model_provider, product_id, name, units,
           DENSE_RANK() OVER (PARTITION BY model_provider ORDER BY units DESC) AS position
    FROM Demand
)
SELECT model_provider, product_id, name, units
FROM RankedDemand
WHERE position = 1
ORDER BY model_provider, product_id;