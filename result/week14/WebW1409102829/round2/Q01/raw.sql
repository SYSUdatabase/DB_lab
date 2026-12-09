SELECT 
  p.product_id,
  p.name,
  p.price
FROM w14.Products p
WHERE p.status = 'active'
ORDER BY p.price ASC, p.product_id ASC