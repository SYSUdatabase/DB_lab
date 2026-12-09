SELECT 
  p.model_provider AS supplier,
  COUNT(p.product_id) AS product_count
FROM w14.Products p
WHERE p.status = 'active'
GROUP BY p.model_provider
HAVING COUNT(p.product_id) > 0
ORDER BY p.model_provider ASC