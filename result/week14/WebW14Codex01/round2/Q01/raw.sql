SELECT product_id, name, price
FROM w14.Products
WHERE status = 'active'
ORDER BY price ASC, product_id ASC;