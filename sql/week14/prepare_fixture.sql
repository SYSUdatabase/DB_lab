:on error exit
SET NOCOUNT ON;
SET XACT_ABORT ON;
IF DB_NAME() NOT LIKE N'TokenHubDB[_]v11[_]WebW14%'
 OR SCHEMA_ID('w14') IS NULL
 THROW 57000,'Install Week 14 on a dedicated test database first',1;
DECLARE @early_user INT=(SELECT MIN(user_id) FROM dbo.Users WHERE status='active' AND created_at<'20260701');
DECLARE @buyer INT=(SELECT user_id FROM dbo.Users WHERE username='web_customer' AND status='active');
DECLARE @admin INT=(SELECT employee_id FROM dbo.Employees WHERE account='web_admin' AND status='active');
IF @early_user IS NULL OR @buyer IS NULL OR @admin IS NULL
 THROW 57007,'Expected clean Week 14 baseline accounts missing',1;
DECLARE @order INT,@other INT,@second INT,@ref VARCHAR(120);
DECLARE @as_of DATETIME2(0)='2026-08-31T23:59:59';
BEGIN TRY
 BEGIN TRANSACTION;
 DECLARE @locked INT;
 EXEC @locked=sys.sp_getapplock @Resource=N'w14.fixture.v1',@LockMode='Exclusive',@LockOwner='Transaction';
 IF @locked<0 THROW 57007,'Week 14 fixture lock was not acquired',1;
 IF EXISTS(SELECT 1 FROM dbo.Products WHERE name IN(N'W14 Other 41K',N'W14 Other 65K'))
  OR EXISTS(SELECT 1 FROM dbo.UpstreamAccount WHERE account_name LIKE N'W14 Fixture %')
  THROW 57007,'Week 14 fixtures already exist or the reserved names are occupied',1;

 INSERT dbo.Products(name,price,model_provider,token_amount,required_upstream_tokens,status,created_at)
 VALUES(N'W14 Other 41K',4.10,'Other',41000,100,'active','20260630'),
       (N'W14 Other 65K',6.50,'Other',65000,100,'active','20260630');
 SELECT @other=product_id FROM dbo.Products WHERE name=N'W14 Other 41K';
 SELECT @second=product_id FROM dbo.Products WHERE name=N'W14 Other 65K';
 -- Fixture marker has no external credential or API access.
 INSERT dbo.UpstreamAccount(provider,account_name,api_key,total_quota,safety_threshold,status,created_at,expires_at)
 VALUES('Other',N'W14 Fixture below',N'w14-local-fixture-marker',100,200,'active','20260630',NULL),
       ('Other',N'W14 Fixture equal',N'w14-local-fixture-marker',200,200,'active','20260630',NULL),
       ('Other',N'W14 Fixture expires',N'w14-local-fixture-marker',100,200,'active','20260630',@as_of),
       ('Other',N'W14 Fixture future',N'w14-local-fixture-marker',100,200,'active','20260901',NULL);
 INSERT dbo.Inventory(account_id,current_quota)
 SELECT a.account_id,a.total_quota FROM dbo.UpstreamAccount a
 WHERE a.account_name LIKE N'W14 Fixture %' AND NOT EXISTS(
  SELECT 1 FROM dbo.Inventory i WHERE i.account_id=a.account_id);

 -- Two pending drafts surround the historical window, each with the same Other item.
 INSERT dbo.Orders(user_id,total_amount,total_tokens,status,created_at)
 VALUES(@early_user,0,0,'pending','20260701');
 SET @order=CONVERT(INT,SCOPE_IDENTITY());
 EXEC dbo.usp_W5_AddMergedOrderItem @order,@other,2,@emit_result=0;
 INSERT dbo.Orders(user_id,total_amount,total_tokens,status,created_at)
 VALUES(@early_user,0,0,'pending','20260901');
 SET @order=CONVERT(INT,SCOPE_IDENTITY());
 EXEC dbo.usp_W5_AddMergedOrderItem @order,@other,1,@emit_result=0;

 -- Both settlement states have an actual synthetic order and balanced token movements.
 INSERT dbo.Orders(user_id,total_amount,total_tokens,status) VALUES(@buyer,0,0,'pending');
 SET @order=CONVERT(INT,SCOPE_IDENTITY());
 EXEC dbo.usp_W5_AddMergedOrderItem @order,@other,1,@emit_result=0;
 EXEC dbo.usp_W6_PayPendingOrder @order,@emit_result=0;
 EXEC dbo.usp_W6_RequestRefund @order,@emit_result=0;
 INSERT dbo.Orders(user_id,total_amount,total_tokens,status) VALUES(@buyer,0,0,'pending');
 SET @order=CONVERT(INT,SCOPE_IDENTITY());
 EXEC dbo.usp_W5_AddMergedOrderItem @order,@second,1,@emit_result=0;
 EXEC dbo.usp_W6_PayPendingOrder @order,@emit_result=0;
 EXEC dbo.usp_W6_RequestRefund @order,@emit_result=0;
 SET @ref=CONCAT('W14-FIXTURE-',@order);
 EXEC dbo.usp_W6_AttestRefundPayout @order,@ref,@admin,@emit_result=0;

 IF NOT EXISTS(SELECT 1 FROM w14.RefundLedger WHERE order_id=@order AND payout_state='settled')
  OR NOT EXISTS(SELECT 1 FROM w14.RefundLedger WHERE payout_state='awaiting_transfer')
  OR (SELECT COUNT(*) FROM dbo.UpstreamAccount a JOIN dbo.Inventory i ON i.account_id=a.account_id
      WHERE a.account_name LIKE N'W14 Fixture %' AND a.total_quota-a.used_quota=i.current_quota)<>4
  THROW 57008,'Fixture accounting did not match its required state',1;
 COMMIT TRANSACTION;
END TRY
BEGIN CATCH
 IF XACT_STATE()<>0 ROLLBACK TRANSACTION;
 THROW;
END CATCH;
SELECT CONVERT(VARCHAR(19),@as_of,126) AS inventory_as_of,2 AS pending_boundary_orders,
 2 AS fixture_refunds,4 AS fixture_inventory_rows;
