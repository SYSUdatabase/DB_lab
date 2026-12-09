SELECT TOP (1) product_id, name, token_amount
FROM w14.Products
WHERE status = 'active'
  AND model_provider = 'Other'
ORDER BY token_amount DESC, product_id ASC;