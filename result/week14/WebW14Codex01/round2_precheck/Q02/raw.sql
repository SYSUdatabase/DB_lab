SELECT TOP (1) p.product_id, p.name, p.token_amount
FROM w14.Products AS p
WHERE p.status = 'active' AND p.model_provider = 'Other'
ORDER BY p.token_amount DESC, p.product_id ASC;