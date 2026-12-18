SELECT CAST(paid_at AS date) AS payment_date, COUNT_BIG(*) AS order_count
FROM w14.Orders
WHERE status IN ('paid', 'refunded', 'partially_refunded')
  AND paid_at >= '20260701'
  AND paid_at < '20260901'
GROUP BY CAST(paid_at AS date)
ORDER BY payment_date ASC;