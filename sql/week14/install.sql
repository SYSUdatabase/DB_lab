:on error exit
SET NOCOUNT ON;
SET XACT_ABORT ON;
IF DB_NAME() NOT LIKE N'TokenHubDB[_]v11[_]WebW14%'
 THROW 57000,'Use a dedicated Week 14 database',1;
IF OBJECT_ID('w12.usp_CompleteOrder','P') IS NULL
 OR OBJECT_ID('w10.fn_SalesSummary','IF') IS NULL
 OR OBJECT_ID('dbo.RefundLedger','U') IS NULL
 THROW 57005,'Install the complete v11 Web baseline through Week 13 first',1;
IF SCHEMA_ID('w14') IS NOT NULL OR DATABASE_PRINCIPAL_ID(N'week14_reader') IS NOT NULL
 THROW 57006,'Week 14 objects already exist',1;
BEGIN TRANSACTION;
EXEC(N'CREATE SCHEMA w14 AUTHORIZATION dbo');
CREATE USER week14_reader WITHOUT LOGIN;
GO
CREATE VIEW w14.Products AS
 SELECT product_id,name,price,model_provider,token_amount,status FROM dbo.Products;
GO
CREATE VIEW w14.Orders AS
 SELECT order_id,status,created_at,paid_at FROM dbo.Orders;
GO
CREATE VIEW w14.OrderDetails AS
 SELECT detail_id,order_id,product_id,quantity,subtotal FROM dbo.OrderDetails;
GO
CREATE VIEW w14.UpstreamAccount AS
 SELECT account_id,provider,safety_threshold,status,created_at,expires_at FROM dbo.UpstreamAccount;
GO
CREATE VIEW w14.Inventory AS
 SELECT account_id,current_quota FROM dbo.Inventory;
GO
CREATE VIEW w14.TokenUsageLogs AS
 SELECT log_id,account_id,tokens_used,upstream_tokens_consumed,used_at FROM dbo.TokenUsageLogs;
GO
CREATE VIEW w14.RefundLedger AS
 SELECT order_id,requested_at,refund_amount,payout_state FROM dbo.RefundLedger;
GO
GRANT SELECT ON OBJECT::w14.Products TO week14_reader;
GRANT SELECT ON OBJECT::w14.Orders TO week14_reader;
GRANT SELECT ON OBJECT::w14.OrderDetails TO week14_reader;
GRANT SELECT ON OBJECT::w14.UpstreamAccount TO week14_reader;
GRANT SELECT ON OBJECT::w14.Inventory TO week14_reader;
GRANT SELECT ON OBJECT::w14.TokenUsageLogs TO week14_reader;
GRANT SELECT ON OBJECT::w14.RefundLedger TO week14_reader;
COMMIT TRANSACTION;
GO
