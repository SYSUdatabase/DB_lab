:on error exit
SET NOCOUNT ON;
SET XACT_ABORT ON;

IF DB_NAME() NOT LIKE N'TokenHubDB[_]v11[_]WebW14%'
   OR SCHEMA_ID(N'w14') IS NULL
    THROW 57000, 'Install Week 14 in a dedicated test database first', 1;

DECLARE @created_before DATETIME2(0) = '2026-06-30T23:59:59';
DECLARE @paid_at DATETIME2(0) = '2026-07-01T00:00:00';
DECLARE @buyer INT = (
    SELECT MIN(user_id) FROM dbo.Users WHERE status = 'active' AND created_at <= @created_before
);
IF @buyer IS NULL
    THROW 57007, 'A buyer registered before the historical payment is required', 1;

BEGIN TRY
    BEGIN TRANSACTION;
    DECLARE @locked INT;
    EXEC @locked = sys.sp_getapplock
        @Resource = N'w14.fixture.v1', @LockMode = 'Exclusive', @LockOwner = 'Transaction';
    IF @locked < 0
        THROW 57007, 'Week 14 fixture lock was not acquired', 1;
    IF EXISTS (SELECT 1 FROM dbo.Products WHERE name = N'W14 Other Time')
        THROW 57007, 'Week 14 temporal fixture already exists or its name is occupied', 1;

    INSERT dbo.Products(name,price,model_provider,token_amount,required_upstream_tokens,status,created_at)
    VALUES (N'W14 Other Time',4.50,'Other',45000,100,'active','20260630');
    DECLARE @product INT = CONVERT(INT,SCOPE_IDENTITY());

    INSERT dbo.Orders(user_id,total_amount,total_tokens,status,created_at)
    VALUES (@buyer,0,0,'pending',@created_before);
    DECLARE @earlier_order INT = CONVERT(INT,SCOPE_IDENTITY());
    EXEC dbo.usp_W5_AddMergedOrderItem @earlier_order,@product,1,@emit_result=0;
    EXEC dbo.usp_W6_PayPendingOrder @earlier_order,@emit_result=0;

    INSERT dbo.Orders(user_id,total_amount,total_tokens,status,created_at)
    VALUES (@buyer,0,0,'pending',@paid_at);
    DECLARE @later_order INT = CONVERT(INT,SCOPE_IDENTITY());
    EXEC dbo.usp_W5_AddMergedOrderItem @later_order,@product,1,@emit_result=0;
    EXEC dbo.usp_W6_PayPendingOrder @later_order,@emit_result=0;

    -- Place only these new fixture payments and their credits at the same historical instant.
    UPDATE dbo.Orders
    SET paid_at = @paid_at
    WHERE order_id IN (@earlier_order,@later_order) AND status = 'paid';
    IF @@ROWCOUNT <> 2
        THROW 57008, 'Expected two completed temporal fixture orders', 1;
    UPDATE l SET credited_at = @paid_at
    FROM dbo.OrderTokenLots l JOIN dbo.OrderDetails d ON d.detail_id = l.detail_id
    WHERE d.order_id IN (@earlier_order,@later_order);
    IF @@ROWCOUNT <> 2
        THROW 57008, 'Expected one credited lot per temporal fixture order', 1;

    COMMIT TRANSACTION;
END TRY
BEGIN CATCH
    IF XACT_STATE() <> 0 ROLLBACK TRANSACTION;
    THROW;
END CATCH;

SELECT @product AS product_id, @earlier_order AS cross_day_order,
       @later_order AS latest_order, @paid_at AS payment_time;
