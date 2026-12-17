:on error exit
SET NOCOUNT ON;
SET XACT_ABORT ON;
IF DB_NAME() <> N'$(DatabaseName)' OR DB_NAME() NOT LIKE N'TokenHubDB[_]v11[_]WebW15_%'
    OR OBJECT_ID(N'w15.SeedManifest', N'U') IS NULL
    THROW 56160, 'Requires the specified isolated Week 15 database', 1;
IF SCHEMA_ID(N'w16') IS NOT NULL
    THROW 56161, 'Week 16 already installed', 1;

BEGIN TRANSACTION;
EXEC(N'CREATE SCHEMA w16 AUTHORIZATION dbo');

-- 次日日历与合成套餐的业务映射独立保存，保留第 15 周源表与签名。
CREATE TABLE w16.forecast_calendar (
    forecast_date date PRIMARY KEY,
    day_type varchar(24) NOT NULL CHECK(day_type IN ('workday','weekend','holiday','adjusted_workday'))
);
INSERT w16.forecast_calendar VALUES ('20261209','workday');
CREATE TABLE w16.product_map (
    product_id int PRIMARY KEY REFERENCES w15.Products(product_id),
    catalog_id int NOT NULL UNIQUE REFERENCES dbo.Products(product_id)
);
INSERT w16.product_map VALUES (101,1),(102,2),(201,5),(301,8);

CREATE TABLE w16.prediction_run (
    run_id bigint IDENTITY PRIMARY KEY,
    started_at datetime2(3) NOT NULL DEFAULT DATEADD(hour,8,SYSUTCDATETIME()),
    finished_at datetime2(3),
    forecast_date date NOT NULL,
    train_start date NOT NULL,
    train_end date NOT NULL,
    test_start date NOT NULL,
    model_name varchar(80) NOT NULL,
    model_version varchar(40) NOT NULL,
    seed bigint,
    source_version varchar(32),
    dataset_sha256 char(64),
    day_type varchar(24),
    status varchar(10) NOT NULL DEFAULT 'running',
    error_message nvarchar(1000),
    CHECK(train_start < test_start AND test_start <= train_end AND DATEADD(day,1,train_end)=forecast_date),
    CHECK((status='running' AND finished_at IS NULL AND error_message IS NULL)
       OR (status='failed' AND finished_at IS NOT NULL AND error_message IS NOT NULL)
       OR (status='success' AND finished_at IS NOT NULL AND error_message IS NULL
           AND dataset_sha256 IS NOT NULL AND source_version IS NOT NULL AND seed IS NOT NULL AND day_type IS NOT NULL))
);

CREATE TABLE w16.prediction_result (
    run_id bigint NOT NULL REFERENCES w16.prediction_run(run_id),
    product_id int NOT NULL REFERENCES w15.Products(product_id),
    catalog_id int NOT NULL,
    provider varchar(16) NOT NULL,
    provider_close bigint NOT NULL CHECK(provider_close >= 0),
    allocated_tokens bigint NOT NULL, CHECK(allocated_tokens BETWEEN 0 AND provider_close),
    tokens_per_unit bigint NOT NULL CHECK(tokens_per_unit > 0),
    current_stock int NOT NULL, CHECK(current_stock >= 0 AND current_stock=allocated_tokens/tokens_per_unit),
    safety_stock int NOT NULL CHECK(safety_stock >= 0),
    raw_prediction float NOT NULL,
    predicted_sales float NOT NULL, CHECK(predicted_sales=CASE WHEN raw_prediction<0 THEN 0 ELSE raw_prediction END),
    rounded_sales int NOT NULL, CHECK(rounded_sales=CEILING(predicted_sales)),
    suggested_restock int NOT NULL,
    CHECK(suggested_restock=CASE WHEN rounded_sales+safety_stock>current_stock
        THEN rounded_sales+safety_stock-current_stock ELSE 0 END),
    PRIMARY KEY(run_id,product_id)
);
CREATE TABLE w16.backtest (
    run_id bigint NOT NULL,
    product_id int NOT NULL,
    sales_date date NOT NULL,
    actual int NOT NULL CHECK(actual>=0),
    raw_prediction float NOT NULL,
    predicted_sales AS (CASE WHEN raw_prediction<0 THEN 0 ELSE raw_prediction END),
    PRIMARY KEY(run_id,product_id,sales_date),
    FOREIGN KEY(run_id,product_id) REFERENCES w16.prediction_result(run_id,product_id)
);
COMMIT;
