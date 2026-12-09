SELECT 
  o.order_id,
  COUNT(DISTINCT od.product_id) AS distinct_product_count
FROM w14.Orders o
JOIN w14.OrderDetails od ON o.order_id = od.order_id
GROUP BY o.order_id
HAVING COUNT(DISTINCT od.product_id) >= 2
ORDER BY o.order_id ASC