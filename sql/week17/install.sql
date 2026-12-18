:on error exit
SET NOCOUNT ON;
SET XACT_ABORT ON;
SET ANSI_NULLS ON;
SET ANSI_PADDING ON;
SET ANSI_WARNINGS ON;
SET ARITHABORT ON;
SET CONCAT_NULL_YIELDS_NULL ON;
SET QUOTED_IDENTIFIER ON;
SET NUMERIC_ROUNDABORT OFF;
IF DB_NAME() <> N'$(DatabaseName)' OR DB_NAME() NOT LIKE N'TokenHubDB[_]v11[_]WebW15_%'
    OR OBJECT_ID(N'w16.prediction_result',N'U') IS NULL
    OR OBJECT_ID(N'w12.usp_ReceiveRestock',N'P') IS NULL
    THROW 56200,'Install Week 17 in the specified isolated Week 16 database',1;
IF SCHEMA_ID(N'w17') IS NOT NULL
    THROW 56200,'Week 17 already installed',1;

BEGIN TRANSACTION;
EXEC(N'CREATE SCHEMA w17 AUTHORIZATION dbo');
CREATE TABLE w17.restock_feedback (
    feedback_id bigint IDENTITY PRIMARY KEY,
    forecast_date date NOT NULL,
    product_id int NULL,
    run_id bigint NULL,
    account_id int NULL,
    employee_id int NULL,
    replay bit NOT NULL,
    suggested_units int NULL,
    suggested_tokens bigint NULL,
    requested_tokens bigint NULL,
    actual_tokens bigint NULL,
    stock_before bigint NULL,
    stock_after bigint NULL,
    task_id int NULL REFERENCES dbo.RestockTask(task_id),
    log_id int NULL REFERENCES dbo.InventoryLog(log_id),
    executed_at datetime2(3) NOT NULL DEFAULT DATEADD(hour,8,SYSUTCDATETIME()),
    status varchar(10) NOT NULL,
    reason nvarchar(1000) NOT NULL,
    error_number int NULL,
    FOREIGN KEY (run_id,product_id) REFERENCES w16.prediction_result(run_id,product_id),
    CHECK (
        (status='completed' AND run_id IS NOT NULL AND product_id IS NOT NULL
            AND suggested_units IS NOT NULL AND suggested_units>0
            AND suggested_tokens IS NOT NULL AND suggested_tokens>0 AND requested_tokens IS NOT NULL
            AND actual_tokens IS NOT NULL AND actual_tokens=requested_tokens AND actual_tokens>0
            AND stock_before IS NOT NULL AND stock_before>=0 AND stock_after IS NOT NULL
            AND stock_after-stock_before=actual_tokens AND task_id IS NOT NULL AND log_id IS NOT NULL
            AND error_number IS NULL)
        OR (status='skipped' AND run_id IS NOT NULL AND product_id IS NOT NULL
            AND suggested_units IS NOT NULL AND suggested_units=0
            AND suggested_tokens IS NOT NULL AND suggested_tokens=0
            AND actual_tokens IS NOT NULL AND actual_tokens=0 AND stock_before IS NOT NULL
            AND stock_after IS NOT NULL AND stock_after=stock_before
            AND task_id IS NULL AND log_id IS NULL AND error_number IS NULL)
        OR (status='failed' AND actual_tokens IS NULL AND stock_before IS NULL AND stock_after IS NULL
            AND task_id IS NULL AND log_id IS NULL AND error_number IS NOT NULL)
    )
);
CREATE UNIQUE INDEX UX_w17_CompletedDayProduct ON w17.restock_feedback(forecast_date,product_id)
    WHERE status='completed';
CREATE UNIQUE INDEX UX_w17_Task ON w17.restock_feedback(task_id) WHERE task_id IS NOT NULL;
CREATE UNIQUE INDEX UX_w17_Log ON w17.restock_feedback(log_id) WHERE log_id IS NOT NULL;
GO
:r sql/week17/restock_transaction.sql
COMMIT;
GO
