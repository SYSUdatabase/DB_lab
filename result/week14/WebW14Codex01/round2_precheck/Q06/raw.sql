SELECT CONVERT(date, o.paid_at) AS paid_date, COUNT_BIG(*) AS order_count
FROM w14.Orders AS o
WHERE o.paid_at >= '20260701' AND o.paid_at < '20260901'
  AND o.status IN ('paid', 'refunded', 'partially_refunded')
GROUP BY CONVERT(date, o.paid_at)
ORDER BY paid_date;