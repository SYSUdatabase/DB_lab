SELECT TOP (1) 
  p.product_id,
  p.name,
  p.token_amount
FROM w14.Products p
WHERE p.model_provider = 'Other'
  AND p.status = 'active'
ORDER BY p.token_amount DESC, p.product_id ASC