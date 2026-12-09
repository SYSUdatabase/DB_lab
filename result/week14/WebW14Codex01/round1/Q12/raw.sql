SELECT order_id, COUNT_BIG(DISTINCT product_id) AS distinct_product_count
FROM w14.OrderDetails
GROUP BY order_id
HAVING COUNT_BIG(DISTINCT product_id) >= 2
ORDER BY order_id ASC;