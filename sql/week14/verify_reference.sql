:on error exit
SET NOCOUNT ON;
IF DB_NAME() NOT LIKE N'TokenHubDB[_]v11[_]WebW14%'
 OR SCHEMA_ID('w14') IS NULL
 THROW 57000,'Use a dedicated Week 14 database with its read-only projections',1;

SELECT CONVERT(varchar(30),SERVERPROPERTY('ProductVersion')) AS product_version,
       CONVERT(varchar(80),SERVERPROPERTY('Edition')) AS edition,compatibility_level
 FROM sys.databases WHERE database_id=DB_ID();
SELECT v.name AS projection,c.column_id,c.name AS column_name,
 TYPE_NAME(c.system_type_id) AS type_name,c.max_length,c.precision,c.scale,c.is_nullable
 FROM sys.views v JOIN sys.columns c ON c.object_id=v.object_id
 WHERE v.schema_id=SCHEMA_ID('w14') ORDER BY v.name,c.column_id;
SELECT OBJECT_NAME(fk.parent_object_id) AS source_table,pc.name AS source_column,
 OBJECT_NAME(fk.referenced_object_id) AS target_table,rc.name AS target_column,CONVERT(INT,1-fk.is_not_trusted) AS trusted
 FROM sys.foreign_keys fk JOIN sys.foreign_key_columns fkc ON fkc.constraint_object_id=fk.object_id
 JOIN sys.columns pc ON pc.object_id=fkc.parent_object_id AND pc.column_id=fkc.parent_column_id
 JOIN sys.columns rc ON rc.object_id=fkc.referenced_object_id AND rc.column_id=fkc.referenced_column_id
 WHERE EXISTS(
  SELECT 1 FROM (VALUES ('OrderDetails','Orders'),('OrderDetails','Products'),
   ('Inventory','UpstreamAccount'),('TokenUsageLogs','UpstreamAccount'),('RefundLedger','Orders')) p(src,dst)
  WHERE OBJECT_NAME(fk.parent_object_id)=p.src AND OBJECT_NAME(fk.referenced_object_id)=p.dst
 ) ORDER BY source_table,target_table,source_column;
SELECT OBJECT_NAME(c.parent_object_id) AS source_table,c.name AS constraint_name,
 CONVERT(INT,1-c.is_not_trusted) AS trusted
 FROM sys.check_constraints c
 WHERE OBJECT_NAME(c.parent_object_id) IN ('Products','Orders','OrderDetails','UpstreamAccount',
       'Inventory','TokenUsageLogs','RefundLedger')
 ORDER BY source_table,constraint_name;

SELECT d.product_id, SUM(CONVERT(bigint,d.quantity)) AS sales_quantity,
       SUM(CONVERT(decimal(38,2),d.subtotal)) AS sales_amount
 INTO #projection_sales
 FROM w14.OrderDetails d JOIN w14.Orders o ON o.order_id=d.order_id
 WHERE o.paid_at>='20260701' AND o.paid_at<'20260901'
 AND o.status IN ('paid','partially_refunded','refunded') GROUP BY d.product_id;
SELECT product_id,sales_quantity,sales_amount INTO #business_sales
 FROM w10.fn_SalesSummary('20260701','20260831');
IF EXISTS(SELECT * FROM #projection_sales EXCEPT SELECT * FROM #business_sales)
 OR EXISTS(SELECT * FROM #business_sales EXCEPT SELECT * FROM #projection_sales)
 THROW 57009,'Projected sales differ from Week 10 gross sales',1;
PRINT 'PASS Q07 projected sales match Week 10 by product, quantity and amount';
GO
EXECUTE AS USER='week14_reader';
:r sql/week14/reference_queries.sql
REVERT;
PRINT 'PASS 14 reference queries executed as week14_reader';
