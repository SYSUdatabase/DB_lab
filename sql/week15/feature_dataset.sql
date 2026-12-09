-- Parameter order for pyodbc: inclusive start, exclusive upper bound.
SET NOCOUNT ON;
DECLARE @start date = ?, @end date = ?;
IF @start IS NULL OR @end IS NULL OR DATEDIFF(day, @start, @end) <> 90
    THROW 56152, 'Week 15 requires a 90-day window', 1;

WITH calendar_window AS (
    SELECT sales_date, day_type FROM w15.Calendar
    WHERE sales_date >= @start AND sales_date < @end
),
daily_sales AS (
    SELECT CONVERT(date, o.paid_at) AS sales_date, d.product_id,
           SUM(CONVERT(bigint, d.quantity)) AS sales_quantity
    FROM w15.Orders AS o
    JOIN w15.OrderDetails AS d ON o.order_id = d.order_id
    WHERE o.paid_at >= @start AND o.paid_at < @end
      AND o.status IN ('paid','partially_refunded','refunded')
    GROUP BY CONVERT(date, o.paid_at), d.product_id
),
daily_provider_inventory AS (
    SELECT i.sales_date, a.model_provider, SUM(i.quota_open) AS provider_quota_open
    FROM w15.InventoryDaily AS i
    JOIN w15.UpstreamAccount AS a ON a.account_id = i.account_id
    JOIN calendar_window AS c ON c.sales_date = i.sales_date
    GROUP BY i.sales_date, a.model_provider
)
SELECT c.sales_date, p.product_id, p.model_provider, c.day_type,
       i.provider_quota_open, COALESCE(s.sales_quantity, CONVERT(bigint, 0)) AS sales_quantity
FROM calendar_window AS c
CROSS JOIN w15.Products AS p
LEFT JOIN daily_sales AS s ON s.sales_date = c.sales_date AND s.product_id = p.product_id
LEFT JOIN daily_provider_inventory AS i
    ON i.sales_date = c.sales_date AND i.model_provider = p.model_provider
ORDER BY c.sales_date, p.product_id;
