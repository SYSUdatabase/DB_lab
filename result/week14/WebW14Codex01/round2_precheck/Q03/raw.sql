SELECT p.model_provider, COUNT_BIG(*) AS product_count
FROM w14.Products AS p
WHERE p.status = 'active'
GROUP BY p.model_provider
ORDER BY p.model_provider;