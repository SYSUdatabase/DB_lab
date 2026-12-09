SELECT d.product_id, p.name, d.quantity, d.subtotal
FROM w14.OrderDetails AS d
INNER JOIN w14.Products AS p ON p.product_id = d.product_id
WHERE d.order_id = 1
ORDER BY d.product_id ASC;