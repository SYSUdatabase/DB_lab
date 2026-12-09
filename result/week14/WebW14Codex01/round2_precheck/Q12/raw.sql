SELECT d.order_id, COUNT_BIG(DISTINCT d.product_id) AS product_count
FROM w14.OrderDetails AS d
GROUP BY d.order_id
HAVING COUNT_BIG(DISTINCT d.product_id) >= 2
ORDER BY d.order_id;