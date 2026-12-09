SELECT 
  p.product_id,
  p.name,
  od.quantity,
  od.subtotal
FROM w14.OrderDetails od
JOIN w14.Products p ON od.product_id = p.product_id
WHERE od.order_id = 1
ORDER BY p.product_id ASC