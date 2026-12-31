:on error exit
SET NOCOUNT ON;
IF DB_NAME() NOT LIKE N'TokenHubDB[_]v11[_]WebW15%' OR OBJECT_ID(N'w17.usp_RestockFromPrediction',N'P') IS NULL
    THROW 56300,'Install Week 17 in a fresh isolated Week 15 batch',1;
IF EXISTS (SELECT 1 FROM w17.restock_feedback)
    THROW 56300,'Use a fresh Week 17 feedback table for this verification',1;

DECLARE @day date='20261209', @employee int, @openai int, @claude int, @gemini int,
        @latest bigint, @failed_run bigint, @partial_run bigint;
SELECT @employee=employee_id FROM dbo.Employees WHERE account='web_admin';
SELECT @openai=account_id FROM dbo.UpstreamAccount WHERE account_name='Web OpenAI';
SELECT @claude=account_id FROM dbo.UpstreamAccount WHERE account_name='Web Claude';
SELECT @gemini=account_id FROM dbo.UpstreamAccount WHERE account_name='Web Gemini';
SELECT TOP (1) @latest=run_id FROM w16.prediction_run
WHERE forecast_date=@day AND status='success' ORDER BY finished_at DESC,run_id DESC;
IF @latest IS NULL OR @employee IS NULL OR @openai IS NULL OR @claude IS NULL OR @gemini IS NULL
    THROW 56300,'Missing baseline prediction or business accounts',1;

BEGIN TRY
    EXEC w17.usp_RestockFromPrediction 102,@openai,@employee,960000,@day;
    THROW 56300,'Expired prediction unexpectedly accepted',1;
END TRY
BEGIN CATCH
    IF ERROR_NUMBER()<>56201 THROW;
END CATCH;
PRINT 'PASS normal execution rejects a historical forecast date';

-- 仅在本脚本要求的隔离库更正期末值。恢复原样本后再验收正常入库。
DECLARE @last date=DATEADD(day,-1,@day), @stale_error int,
        @initial_stock bigint=(SELECT current_quota FROM dbo.Inventory WHERE account_id=@claude),
        @initial_tasks int=(SELECT COUNT(*) FROM dbo.RestockTask),
        @initial_logs int=(SELECT COUNT(*) FROM dbo.InventoryLog),
        @initial_audits int=(SELECT COUNT(*) FROM w11.InventoryAudit);
UPDATE w15.InventoryDaily SET quota_delta=quota_delta+960000,quota_close=quota_close+960000
WHERE account_id=21 AND sales_date=@last AND quota_close=911327;
IF @@ROWCOUNT<>1 THROW 56300,'Unexpected Claude closing balance in the frozen sample',1;
BEGIN TRY
    EXEC w17.usp_RestockFromPrediction 201,@claude,@employee,960000,@day,@replay=1;
END TRY
BEGIN CATCH
    SET @stale_error=ERROR_NUMBER();
END CATCH;
UPDATE w15.InventoryDaily SET quota_delta=quota_delta-960000,quota_close=quota_close-960000
WHERE account_id=21 AND sales_date=@last AND quota_close=1871327;
IF @@ROWCOUNT<>1 THROW 56300,'Could not restore the inventory snapshot',1;
IF @stale_error IS NULL OR @stale_error<>56211
    THROW 56300,'Stale closing inventory must reject restocking with 56211',1;
IF @@TRANCOUNT<>0 OR @initial_stock<>(SELECT current_quota FROM dbo.Inventory WHERE account_id=@claude)
   OR @initial_tasks<>(SELECT COUNT(*) FROM dbo.RestockTask)
   OR @initial_logs<>(SELECT COUNT(*) FROM dbo.InventoryLog)
   OR @initial_audits<>(SELECT COUNT(*) FROM w11.InventoryAudit)
   OR (SELECT COUNT(*) FROM w17.restock_feedback
       WHERE forecast_date=@day AND product_id=201 AND run_id=@latest AND account_id=@claude
         AND status='failed' AND error_number=56211 AND requested_tokens=960000
         AND task_id IS NULL AND log_id IS NULL AND actual_tokens IS NULL)<>1
    THROW 56300,'Stale forecast changed inventory or lost failure feedback',1;
PRINT 'PASS stale closing inventory rejected (56211), no business writes, failure feedback preserved';

INSERT w16.prediction_run
    (forecast_date,train_start,train_end,test_start,model_name,model_version,status,finished_at,error_message)
SELECT forecast_date,train_start,train_end,test_start,'w17-test','w17-test','failed',
       DATEADD(hour,8,SYSUTCDATETIME()),N'Injected failed run'
FROM w16.prediction_run WHERE run_id=@latest;
SET @failed_run=SCOPE_IDENTITY();
INSERT w16.prediction_run
    (forecast_date,train_start,train_end,test_start,model_name,model_version,status,finished_at,seed,
     source_version,dataset_sha256,day_type)
SELECT forecast_date,train_start,train_end,test_start,'w17-test','w17-test','success',
       DATEADD(hour,8,SYSUTCDATETIME()),seed,source_version,dataset_sha256,day_type
FROM w16.prediction_run WHERE run_id=@latest;
SET @partial_run=SCOPE_IDENTITY();
INSERT w16.prediction_result SELECT @partial_run,product_id,catalog_id,provider,provider_close,
    allocated_tokens,tokens_per_unit,current_stock,safety_stock,raw_prediction,predicted_sales,
    rounded_sales,suggested_restock
FROM w16.prediction_result WHERE run_id=@latest AND product_id=102;

DECLARE @before bigint=(SELECT current_quota FROM dbo.Inventory WHERE account_id=@openai);
DECLARE @audit_before int=(SELECT COUNT(*) FROM w11.InventoryAudit WHERE account_id=@openai);
DECLARE @tasks_before int=(SELECT COUNT(*) FROM dbo.RestockTask WHERE account_id=@openai);
DECLARE @logs_before int=(SELECT COUNT(*) FROM dbo.InventoryLog WHERE account_id=@openai);
BEGIN TRY
    EXEC w17.usp_RestockFromPrediction 102,@claude,@employee,960000,@day,@replay=1;
    THROW 56300,'A mismatched provider unexpectedly passed',1;
END TRY
BEGIN CATCH
    IF ERROR_NUMBER()<>56205 THROW;
END CATCH;
BEGIN TRY
    EXEC w17.usp_RestockFromPrediction 102,@openai,@employee,900000,@day,@replay=1;
    THROW 56300,'A quantity difference without an explanation unexpectedly passed',1;
END TRY
BEGIN CATCH
    IF ERROR_NUMBER()<>56207 THROW;
END CATCH;
EXEC sys.sp_set_session_context @key=N'w12.fail_point',@value=N'restock_after_inventory';
BEGIN TRY
    EXEC w17.usp_RestockFromPrediction 102,@openai,@employee,960000,@day,@replay=1;
    THROW 56300,'The injected failure did not interrupt restocking',1;
END TRY
BEGIN CATCH
    EXEC sys.sp_set_session_context @key=N'w12.fail_point',@value=NULL;
    IF ERROR_NUMBER()<>54491 THROW;
END CATCH;
IF @@TRANCOUNT<>0 OR @before<>(SELECT current_quota FROM dbo.Inventory WHERE account_id=@openai)
   OR @audit_before<>(SELECT COUNT(*) FROM w11.InventoryAudit WHERE account_id=@openai)
   OR @tasks_before<>(SELECT COUNT(*) FROM dbo.RestockTask WHERE account_id=@openai)
   OR @logs_before<>(SELECT COUNT(*) FROM dbo.InventoryLog WHERE account_id=@openai)
   OR NOT EXISTS (SELECT 1 FROM w17.restock_feedback WHERE error_number=54491 AND status='failed'
                  AND run_id=@latest AND task_id IS NULL AND actual_tokens IS NULL)
    THROW 56300,'Rollback or separately committed failure feedback mismatch',1;
PRINT 'PASS provider and difference checks, and injected rollback with persistent failure feedback';

EXEC w17.usp_RestockFromPrediction 101,@openai,@employee,@forecast_date=@day,@replay=1;
EXEC w17.usp_RestockFromPrediction 102,@openai,@employee,900000,@day,N'Partial delivery',@replay=1;
EXEC w17.usp_RestockFromPrediction 201,@claude,@employee,960000,@day,@replay=1;
EXEC w17.usp_RestockFromPrediction 301,@gemini,@employee,480000,@day,@replay=1;
BEGIN TRY
    EXEC w17.usp_RestockFromPrediction 102,@openai,@employee,960000,@day,@replay=1;
    THROW 56300,'Duplicate restock unexpectedly passed',1;
END TRY
BEGIN CATCH
    IF ERROR_NUMBER()<>56208 THROW;
END CATCH;
IF @before+900000<>(SELECT current_quota FROM dbo.Inventory WHERE account_id=@openai)
   OR @audit_before+1<>(SELECT COUNT(*) FROM w11.InventoryAudit WHERE account_id=@openai)
   OR NOT EXISTS (SELECT 1 FROM w17.restock_feedback WHERE product_id=101 AND status='skipped'
                  AND run_id=@latest AND suggested_tokens=0 AND task_id IS NULL)
   OR (SELECT COUNT(*) FROM w17.restock_feedback WHERE status='completed' AND run_id=@latest)<>3
   OR (SELECT SUM(actual_tokens) FROM w17.restock_feedback WHERE status='completed')<>2340000
   OR EXISTS (
       SELECT 1 FROM w17.restock_feedback f
       LEFT JOIN dbo.RestockTask t ON t.task_id=f.task_id
       LEFT JOIN dbo.InventoryLog l ON l.log_id=f.log_id
       WHERE f.status='completed' AND
         (t.task_id IS NULL OR t.status<>'completed' OR t.target_amount<>f.suggested_tokens
          OR t.actual_amount<>f.actual_tokens OR t.account_id<>f.account_id OR l.log_id IS NULL
          OR l.reference_id<>f.task_id OR l.reference_type<>'restock_task'
          OR l.change_amount<>f.actual_tokens OR f.stock_after-f.stock_before<>f.actual_tokens))
    THROW 56300,'Restock, repeat protection, or inventory reconciliation mismatch',1;
PRINT 'PASS latest eligible run, zero suggestion, three receipts, inventory and duplicate check';

DELETE w16.prediction_result WHERE run_id=@partial_run;
DELETE w16.prediction_run WHERE run_id IN (@failed_run,@partial_run);
SELECT f.feedback_id,f.forecast_date,f.run_id,f.product_id,p.predicted_sales,f.suggested_units,
       f.suggested_tokens,f.requested_tokens,f.actual_tokens,f.stock_before,f.stock_after,
       f.task_id,f.log_id,f.status,f.error_number,f.reason,f.executed_at
FROM w17.restock_feedback f
LEFT JOIN w16.prediction_result p ON p.run_id=f.run_id AND p.product_id=f.product_id
ORDER BY f.feedback_id;
