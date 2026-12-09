:on error exit
SET NOCOUNT ON;
IF DB_NAME() NOT LIKE N'TokenHubDB[_]v11[_]WebW14%'
 THROW 57000,'Use a dedicated Week 14 database',1;
IF DATABASE_PRINCIPAL_ID(N'week14_reader') IS NULL
 THROW 57001,'Week 14 read-only principal is missing',1;

CREATE TABLE #permission_target(object_name SYSNAME NOT NULL, read_allowed BIT NOT NULL);
INSERT #permission_target
 SELECT QUOTENAME(SCHEMA_NAME(schema_id))+N'.'+QUOTENAME(name),0
 FROM sys.tables WHERE is_ms_shipped=0;
INSERT #permission_target
 SELECT QUOTENAME(SCHEMA_NAME(schema_id))+N'.'+QUOTENAME(name),0
 FROM sys.views WHERE is_ms_shipped=0 AND schema_id<>SCHEMA_ID(N'w14');
INSERT #permission_target VALUES
 (N'[w14].[Products]',1),(N'[w14].[Orders]',1),(N'[w14].[OrderDetails]',1),
 (N'[w14].[UpstreamAccount]',1),(N'[w14].[Inventory]',1),
 (N'[w14].[TokenUsageLogs]',1),(N'[w14].[RefundLedger]',1);
DECLARE @table SYSNAME,@permission SYSNAME,@want INT,@statement NVARCHAR(4000);
DECLARE targets CURSOR LOCAL FAST_FORWARD FOR
 SELECT t.object_name,v.permission,
    CASE WHEN v.permission=N'SELECT' THEN t.read_allowed ELSE 0 END
 FROM #permission_target t CROSS JOIN
 (VALUES(N'SELECT'),(N'INSERT'),(N'UPDATE'),(N'DELETE')) v(permission);

EXECUTE AS USER='week14_reader';
BEGIN TRY
 OPEN targets;
 FETCH NEXT FROM targets INTO @table,@permission,@want;
 WHILE @@FETCH_STATUS=0
 BEGIN
  IF COALESCE(HAS_PERMS_BY_NAME(@table,'OBJECT',@permission),0)<>@want
  BEGIN
   DECLARE @message NVARCHAR(2048)=CONCAT(@permission,N' ',@table,N' unexpected permission');
   THROW 57002,@message,1;
  END;
  IF @permission=N'SELECT' AND @want=1
  BEGIN
   SET @statement=N'SELECT TOP(0) * FROM '+@table;
   EXEC sys.sp_executesql @statement;
  END;
  FETCH NEXT FROM targets INTO @table,@permission,@want;
 END;
 CLOSE targets;
 DEALLOCATE targets;
 IF HAS_PERMS_BY_NAME(DB_NAME(),'DATABASE','CREATE TABLE')<>0
  OR HAS_PERMS_BY_NAME(DB_NAME(),'DATABASE','CREATE VIEW')<>0
  OR HAS_PERMS_BY_NAME(DB_NAME(),'DATABASE','EXECUTE')<>0
  THROW 57002,'Unexpected database-wide write or execute permission',1;

 BEGIN TRY
  EXEC sys.sp_executesql N'SELECT TOP(0) user_id FROM dbo.Users';
  THROW 57003,'Direct table read unexpectedly succeeded',1;
 END TRY
 BEGIN CATCH
  IF ERROR_NUMBER()<>229 THROW;
 END CATCH;
 BEGIN TRY
  EXEC sys.sp_executesql N'UPDATE w14.Products SET price=price WHERE 1=0';
  THROW 57004,'Projection write unexpectedly succeeded',1;
 END TRY
 BEGIN CATCH
  IF ERROR_NUMBER()<>229 THROW;
 END CATCH;
 REVERT;
END TRY
BEGIN CATCH
 REVERT;
 THROW;
END CATCH;
SELECT object_name,read_allowed AS select_allowed,0 AS insert_allowed,0 AS update_allowed,0 AS delete_allowed
 FROM #permission_target ORDER BY object_name;
PRINT 'PASS Week 14 actual projection reads, table/view and DB permissions, and SQL error 229';
