:on error exit
SET NOCOUNT ON;
DECLARE @id bigint=(SELECT MAX(run_id) FROM w16.prediction_run WHERE status='success');
IF @id IS NULL THROW 56162,'No successful run',1;

IF EXISTS (
    SELECT 1
    FROM w16.prediction_result p
    JOIN w16.prediction_run r ON r.run_id=p.run_id
    OUTER APPLY (
        SELECT SUM(i.quota_close) AS balance
        FROM w15.UpstreamAccount a
        JOIN w15.InventoryDaily i ON i.account_id=a.account_id
        WHERE i.sales_date=r.train_end AND a.model_provider=p.provider
    ) s
    WHERE p.run_id=@id AND (s.balance IS NULL OR s.balance<>p.provider_close)
) THROW 56166,'Inventory snapshot mismatch',1;

SELECT r.run_id,r.started_at,r.finished_at,r.status,r.error_message,r.forecast_date,r.train_start,
       r.train_end,r.test_start,r.model_name,r.model_version,r.seed,r.source_version,
       r.dataset_sha256,r.day_type,
       (SELECT COUNT(*) FROM w16.prediction_result p WHERE p.run_id=r.run_id) AS results,
       (SELECT COUNT(*) FROM w16.backtest b WHERE b.run_id=r.run_id) AS test_rows
FROM w16.prediction_run r ORDER BY r.run_id;

IF EXISTS (
    SELECT 1 FROM w16.prediction_run r
    CROSS APPLY (SELECT COUNT(*) n FROM w16.prediction_result WHERE run_id=r.run_id) p
    CROSS APPLY (SELECT COUNT(*) n FROM w16.backtest WHERE run_id=r.run_id) b
    WHERE (r.status='success' AND (p.n<>4 OR b.n<>72))
       OR (r.status='failed' AND (p.n<>0 OR b.n<>0))
) THROW 56163,'Run detail count mismatch',1;

IF EXISTS (
    SELECT provider FROM w16.prediction_result WHERE run_id=@id GROUP BY provider
    HAVING SUM(allocated_tokens)>MIN(provider_close) OR MIN(provider_close)<>MAX(provider_close)
) THROW 56164,'Shared quota counted twice',1;

IF EXISTS (
    SELECT 1 FROM w16.prediction_result p JOIN w16.prediction_run r ON r.run_id=p.run_id
    CROSS APPLY (
        SELECT COUNT(*) n, MIN(sales_date) lo, MAX(sales_date) hi,
            CEILING(SUM(CASE WHEN sales_date>DATEADD(day,-7,x.train_end) THEN actual ELSE 0 END)/14.0) safety
        FROM w16.backtest b JOIN w16.prediction_run x ON x.run_id=b.run_id WHERE b.run_id=p.run_id AND b.product_id=p.product_id
    ) t
    WHERE p.run_id=@id AND (t.n<>18 OR t.lo<>r.test_start OR t.hi<>r.train_end OR t.safety<>p.safety_stock)
) THROW 56165,'Invalid test period or safety stock',1;

SELECT p.*,p.suggested_restock*p.tokens_per_unit AS suggested_tokens
FROM w16.prediction_result p WHERE run_id=@id ORDER BY product_id;

SELECT product_id, COUNT(*) AS observations, AVG(ABS(actual-predicted_sales)) AS mae,
       SQRT(AVG(SQUARE(actual-predicted_sales))) AS rmse,
       SUM(CASE WHEN raw_prediction<0 THEN 1 ELSE 0 END) AS clipped
FROM w16.backtest WHERE run_id=@id GROUP BY ROLLUP(product_id);

SELECT run_id,product_id,sales_date,actual,raw_prediction,predicted_sales
FROM w16.backtest WHERE run_id=@id ORDER BY sales_date,product_id;
