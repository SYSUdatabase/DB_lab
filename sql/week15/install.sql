:on error exit
SET NOCOUNT ON;
SET XACT_ABORT ON;
IF DB_NAME() <> N'$(DatabaseName)'
   OR DB_NAME() NOT LIKE N'TokenHubDB[_]v11[_]WebW15%'
   OR OBJECT_ID(N'w12.usp_CompleteOrder', N'P') IS NULL
    THROW 56150, 'Week 15 requires the specified isolated WebW15 v1.1 database', 1;
IF SCHEMA_ID(N'w15') IS NOT NULL
    THROW 56151, 'Week 15 schema is already installed', 1;

BEGIN TRANSACTION;
EXEC(N'CREATE SCHEMA w15 AUTHORIZATION dbo');

CREATE TABLE w15.Calendar (
    sales_date date NOT NULL PRIMARY KEY,
    day_type varchar(24) NOT NULL
        CHECK (day_type IN ('workday','weekend','holiday','adjusted_workday'))
);
CREATE TABLE w15.Products (
    product_id int NOT NULL PRIMARY KEY,
    product_name nvarchar(60) NOT NULL UNIQUE,
    model_provider varchar(16) NOT NULL
        CHECK (model_provider IN ('OpenAI','Claude','Gemini','Other'))
);
CREATE TABLE w15.Orders (
    order_id int NOT NULL PRIMARY KEY,
    created_at datetime2(0) NOT NULL,
    paid_at datetime2(0) NULL,
    status varchar(24) NOT NULL,
    CHECK ((status IN ('paid','partially_refunded','refunded') AND paid_at >= created_at
                AND paid_at IS NOT NULL)
        OR (status IN ('pending','cancelled') AND paid_at IS NULL))
);
CREATE INDEX IX_W15_Orders_Payment ON w15.Orders(paid_at, order_id) INCLUDE (status);
CREATE TABLE w15.OrderDetails (
    order_id int NOT NULL REFERENCES w15.Orders(order_id),
    product_id int NOT NULL REFERENCES w15.Products(product_id),
    quantity int NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (order_id, product_id)
);
CREATE TABLE w15.UpstreamAccount (
    account_id int NOT NULL PRIMARY KEY,
    model_provider varchar(16) NOT NULL
        CHECK (model_provider IN ('OpenAI','Claude','Gemini','Other'))
);
CREATE TABLE w15.InventoryDaily (
    sales_date date NOT NULL REFERENCES w15.Calendar(sales_date),
    account_id int NOT NULL REFERENCES w15.UpstreamAccount(account_id),
    quota_open bigint NOT NULL CHECK (quota_open >= 0),
    quota_delta bigint NOT NULL,
    quota_close bigint NOT NULL CHECK (quota_close >= 0),
    PRIMARY KEY (sales_date, account_id),
    CHECK (CONVERT(decimal(38,0), quota_open) + quota_delta = quota_close)
);
CREATE TABLE w15.SeedManifest (
    singleton tinyint NOT NULL PRIMARY KEY CHECK (singleton = 1),
    seed bigint NOT NULL,
    algorithm_version varchar(24) NOT NULL,
    input_sha256 char(64) NOT NULL
);
COMMIT TRANSACTION;
