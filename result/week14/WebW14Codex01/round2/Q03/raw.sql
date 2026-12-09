SELECT model_provider AS provider, COUNT_BIG(*) AS active_product_count
FROM w14.Products
WHERE status = 'active'
GROUP BY model_provider
ORDER BY model_provider ASC;