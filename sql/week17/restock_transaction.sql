CREATE PROCEDURE w17.usp_RestockFromPrediction
    @product_id int,
    @account_id int,
    @employee_id int,
    @actual_tokens bigint=NULL,
    @forecast_date date=NULL,
    @difference_reason nvarchar(500)=NULL,
    @replay bit=0
AS
BEGIN
    SET NOCOUNT ON;
    IF @@TRANCOUNT<>0 OR (@@OPTIONS & 2)=2
        THROW 56209,'Run forecast restocking in autocommit mode without an outer transaction',1;
    SET XACT_ABORT ON;
    SET ANSI_PADDING ON;
    SET ANSI_WARNINGS ON;
    SET ARITHABORT ON;
    SET CONCAT_NULL_YIELDS_NULL ON;
    SET NUMERIC_ROUNDABORT OFF;

    DECLARE @now datetime2(3)=DATEADD(hour,8,SYSUTCDATETIME());
    DECLARE @today date=CONVERT(date,@now);
    SET @forecast_date=COALESCE(@forecast_date,@today);
    SET @replay=COALESCE(@replay,0);
    SET @difference_reason=NULLIF(TRIM(@difference_reason),N'');

    DECLARE @run_id bigint,@train_end date,@provider varchar(50),@units int,@unit_tokens bigint,
            @suggested bigint,@before bigint,@after bigint,@task_id int,@log_id int,
            @feedback_id bigint,@lock_result int,@status varchar(10),@reason nvarchar(1000);
    BEGIN TRY
        IF (@replay=0 AND @forecast_date<>@today)
           OR (@replay=1 AND (@forecast_date>@today OR NOT EXISTS
              (SELECT 1 FROM w16.forecast_calendar WHERE forecast_date=@forecast_date)))
            THROW 56201,'Forecast date is outside the execution day or registered replay calendar',1;
        IF @product_id IS NULL OR NOT EXISTS (SELECT 1 FROM w15.Products WHERE product_id=@product_id)
            THROW 56202,'Prediction product does not exist',1;

        BEGIN TRANSACTION;
        DECLARE @resource nvarchar(255)=CONCAT(N'TokenHub.ForecastRestock.',@forecast_date,N'.',@product_id);
        EXEC @lock_result=sys.sp_getapplock @Resource=@resource,@LockMode='Exclusive',
             @LockOwner='Transaction',@LockTimeout=10000;
        IF @lock_result<0 THROW 56210,'Forecast restock lock could not be acquired',1;
        SET @now=DATEADD(hour,8,SYSUTCDATETIME());
        IF @replay=0 AND @forecast_date<>CONVERT(date,@now)
            THROW 56201,'Forecast date changed while waiting for the restock lock',1;
        IF EXISTS (SELECT 1 FROM w17.restock_feedback
                   WHERE forecast_date=@forecast_date AND product_id=@product_id AND status='completed')
            THROW 56208,'Product already replenished for this forecast date',1;

        SELECT TOP (1) @run_id=r.run_id,@train_end=r.train_end,@provider=p.provider,
                       @units=p.suggested_restock,@unit_tokens=p.tokens_per_unit
        FROM w16.prediction_run r WITH (HOLDLOCK)
        JOIN w16.prediction_result p WITH (HOLDLOCK) ON p.run_id=r.run_id AND p.product_id=@product_id
        JOIN w15.SeedManifest s ON s.seed=r.seed AND s.algorithm_version=r.source_version
        JOIN w16.forecast_calendar d ON d.forecast_date=r.forecast_date AND d.day_type=r.day_type
        WHERE r.status='success' AND r.forecast_date=@forecast_date
          AND r.finished_at>=r.started_at AND r.finished_at<=@now
          AND NOT EXISTS (
              SELECT 1 FROM w15.Products source_product
              LEFT JOIN w16.product_map m ON m.product_id=source_product.product_id
              LEFT JOIN dbo.Products catalog ON catalog.product_id=m.catalog_id
              LEFT JOIN w16.prediction_result q ON q.product_id=source_product.product_id AND q.run_id=r.run_id
              OUTER APPLY (
                  SELECT COUNT(*) n,MIN(sales_date) first_day,MAX(sales_date) last_day
                  FROM w16.backtest b WHERE b.run_id=r.run_id AND b.product_id=source_product.product_id
              ) coverage
              WHERE q.product_id IS NULL OR catalog.product_id IS NULL OR q.catalog_id<>catalog.product_id
                 OR q.provider<>catalog.model_provider OR q.provider<>source_product.model_provider
                 OR q.tokens_per_unit<>catalog.required_upstream_tokens
                 OR coverage.n<>DATEDIFF(day,r.test_start,r.train_end)+1
                 OR coverage.first_day<>r.test_start OR coverage.last_day<>r.train_end
          )
        ORDER BY r.finished_at DESC,r.run_id DESC;
        IF @run_id IS NULL THROW 56203,'No complete successful forecast for the requested date',1;

        SET @suggested=TRY_CONVERT(bigint,CONVERT(decimal(38,0),@units)*@unit_tokens);
        IF @suggested IS NULL THROW 56206,'Forecast quantity exceeds the inventory unit range',1;

        -- 日销量文件只含期初额度。按训练末日重算整批供应商期末值，并保持读锁至事务结束。
        IF EXISTS (
            SELECT 1
            FROM w16.prediction_result q WITH (HOLDLOCK)
            OUTER APPLY (
                SELECT SUM(CONVERT(decimal(38,0),i.quota_close)) AS balance,
                       COUNT_BIG(*) AS accounts,COUNT_BIG(i.account_id) AS snapshots
                FROM w15.UpstreamAccount a WITH (HOLDLOCK)
                LEFT JOIN w15.InventoryDaily i WITH (HOLDLOCK)
                  ON i.account_id=a.account_id AND i.sales_date=@train_end
                WHERE a.model_provider=q.provider
            ) stock
            WHERE q.run_id=@run_id AND (stock.balance IS NULL OR stock.accounts<>stock.snapshots
                                       OR stock.balance<>q.provider_close)
        ) THROW 56211,'Forecast inventory snapshot is missing or changed; revalidate and predict again',1;

        IF NOT EXISTS (
            SELECT 1 FROM dbo.Employees e JOIN dbo.Roles r ON r.role_id=e.role_id
            WHERE e.employee_id=@employee_id AND e.status='active' AND r.role_name IN ('staff','admin')
        ) THROW 56204,'An active stock operator is required',1;

        EXEC w12.usp_LockInventoryProvider @provider;
        SELECT @before=i.current_quota
        FROM dbo.UpstreamAccount a WITH(UPDLOCK,HOLDLOCK)
        JOIN dbo.Inventory i WITH(UPDLOCK,HOLDLOCK) ON i.account_id=a.account_id
        WHERE a.account_id=@account_id AND a.provider=@provider AND a.status IN ('active','depleted')
          AND a.created_at<=@now AND (a.expires_at IS NULL OR a.expires_at>@now);
        IF @before IS NULL THROW 56205,'No eligible inventory account for the forecast provider',1;

        IF @suggested=0
        BEGIN
            IF COALESCE(@actual_tokens,0)<>0 THROW 56207,'A zero suggestion cannot trigger a receipt',1;
            SET @actual_tokens=0;
            SET @after=@before;
            SET @status='skipped';
            SET @reason=N'No replenishment requested by the forecast';
        END
        ELSE
        BEGIN
            IF @actual_tokens IS NULL OR @actual_tokens<=0
                THROW 56207,'A positive received amount is required',1;
            IF @actual_tokens<>@suggested AND @difference_reason IS NULL
                THROW 56207,'State the reason when the received amount differs from the suggestion',1;
            INSERT dbo.RestockTask(account_id,trigger_reason,restock_method,target_amount,created_by,assigned_to,status)
            VALUES (@account_id,'scheduled','manual_purchase',@suggested,@employee_id,@employee_id,'pending');
            SET @task_id=SCOPE_IDENTITY();
            EXEC w12.usp_ReceiveRestock @task_id,@actual_tokens,@emit_result=0;
            SELECT @after=current_quota FROM dbo.Inventory WHERE account_id=@account_id;
            SELECT @log_id=log_id FROM dbo.InventoryLog
            WHERE account_id=@account_id AND reference_type='restock_task'
              AND reference_id=@task_id AND change_type='restock';
            SET @status='completed';
            SET @reason=COALESCE(@difference_reason,N'Received the suggested quantity');
        END;

        INSERT w17.restock_feedback
            (forecast_date,product_id,run_id,account_id,employee_id,replay,suggested_units,suggested_tokens,
             requested_tokens,actual_tokens,stock_before,stock_after,task_id,log_id,status,reason)
        VALUES (@forecast_date,@product_id,@run_id,@account_id,@employee_id,@replay,@units,@suggested,
                @actual_tokens,@actual_tokens,@before,@after,@task_id,@log_id,@status,@reason);
        SET @feedback_id=SCOPE_IDENTITY();
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF XACT_STATE()<>0 ROLLBACK TRANSACTION;
        INSERT w17.restock_feedback
            (forecast_date,product_id,run_id,account_id,employee_id,replay,suggested_units,suggested_tokens,
             requested_tokens,status,reason,error_number)
        VALUES (@forecast_date,@product_id,@run_id,@account_id,@employee_id,@replay,@units,@suggested,
                @actual_tokens,'failed',LEFT(ERROR_MESSAGE(),1000),ERROR_NUMBER());
        THROW;
    END CATCH;

    SELECT f.*,p.predicted_sales FROM w17.restock_feedback f
    JOIN w16.prediction_result p ON p.run_id=f.run_id AND p.product_id=f.product_id
    WHERE f.feedback_id=@feedback_id;
END;
GO
