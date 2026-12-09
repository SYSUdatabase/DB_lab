SELECT 
    CAST(ORDER_DATE AS DATE) AS payment_date,
    COUNT(*) AS order_count
FROM (
    SELECT 
        o.created_at AS ORDER_DATE
    FROM w14.Orders o
    WHERE o.paid_at IS NOT NULL
        AND o.status IN ('paid', 'partially_refunded', 'refunded')
        AND o.paid_at >= '2026-07-01 00:00:00'
        AND o.paid_at < '2026-09-01 00:00:00'
) AS valid_orders
GROUP BY CAST(ORDER_DATE AS DATE)
ORDER BY payment_date ASC