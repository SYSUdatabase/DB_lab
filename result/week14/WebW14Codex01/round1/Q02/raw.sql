SELECT TOP (1) product_id, name, token_amount
FROM w14.Products
WHERE model_provider = 'Other'
  AND status = 'active'
ORDER BY token_amount DESC, product_id ASC;