-- Q01
SELECT product_id,name,price FROM w14.Products
 WHERE status='active'
 ORDER BY price,product_id;
-- Q02
SELECT TOP (1) product_id,name,token_amount FROM w14.Products
 WHERE status='active' AND model_provider='Other'
 ORDER BY token_amount DESC,product_id;
-- Q03
SELECT model_provider,COUNT_BIG(*) AS active_products FROM w14.Products
 WHERE status='active'
 GROUP BY model_provider ORDER BY model_provider;
-- Q04
SELECT order_id,created_at FROM w14.Orders
 WHERE status='pending' AND created_at>='20260701' AND created_at<'20260901'
 ORDER BY created_at,order_id;
-- Q05
SELECT d.product_id,p.name,d.quantity,d.subtotal
 FROM w14.OrderDetails d JOIN w14.Products p ON p.product_id=d.product_id
 WHERE d.order_id=1
 ORDER BY d.product_id;
-- Q06
SELECT CONVERT(date,paid_at) AS sales_date,COUNT_BIG(*) AS order_count
 FROM w14.Orders WHERE paid_at>='20260701' AND paid_at<'20260901'
 AND status IN ('paid','partially_refunded','refunded')
 GROUP BY CONVERT(date,paid_at) ORDER BY sales_date;
-- Q07
SELECT d.product_id,p.name,SUM(CONVERT(bigint,d.quantity)) AS sales_quantity,
 SUM(CONVERT(decimal(38,2),d.subtotal)) AS sales_amount
 FROM w14.Orders o JOIN w14.OrderDetails d ON d.order_id=o.order_id
 JOIN w14.Products p ON p.product_id=d.product_id
 WHERE o.paid_at>='20260701' AND o.paid_at<'20260901'
 AND o.status IN ('paid','partially_refunded','refunded')
 GROUP BY d.product_id,p.name ORDER BY d.product_id;
-- Q08
SELECT a.account_id,a.provider,i.current_quota,a.safety_threshold
 FROM w14.UpstreamAccount a JOIN w14.Inventory i ON i.account_id=a.account_id
 WHERE a.status='active' AND a.created_at<='2026-08-31T23:59:59'
 AND (a.expires_at IS NULL OR a.expires_at>'2026-08-31T23:59:59')
 AND i.current_quota<a.safety_threshold
 ORDER BY a.account_id;
-- Q09
SELECT a.provider,SUM(CONVERT(bigint,l.tokens_used)) AS customer_tokens,
 SUM(CONVERT(bigint,l.upstream_tokens_consumed)) AS upstream_tokens
 FROM w14.TokenUsageLogs l JOIN w14.UpstreamAccount a ON a.account_id=l.account_id
 WHERE l.used_at>='20260701' AND l.used_at<'20260901'
 GROUP BY a.provider ORDER BY a.provider;
-- Q10
SELECT payout_state,COUNT_BIG(*) AS order_count,
 SUM(CONVERT(decimal(38,2),refund_amount)) AS refund_amount
 FROM w14.RefundLedger WHERE requested_at>='20260701' AND requested_at<'21000101'
 GROUP BY payout_state ORDER BY payout_state;
-- Q11
SELECT p.product_id,p.name FROM w14.Products p
 WHERE p.status='active' AND NOT EXISTS (
  SELECT 1 FROM w14.OrderDetails d JOIN w14.Orders o ON o.order_id=d.order_id
  WHERE d.product_id=p.product_id AND o.paid_at>='20260701' AND o.paid_at<'20260901'
  AND o.status IN ('paid','partially_refunded','refunded')
 ) ORDER BY p.product_id;
-- Q12
SELECT order_id,COUNT_BIG(DISTINCT product_id) AS product_count FROM w14.OrderDetails
 GROUP BY order_id HAVING COUNT_BIG(DISTINCT product_id)>=2 ORDER BY order_id;
-- Q13
WITH sales AS (
 SELECT p.model_provider,d.product_id,p.name,SUM(CONVERT(bigint,d.quantity)) AS sales_quantity
 FROM w14.OrderDetails d JOIN w14.Orders o ON d.order_id=o.order_id
 JOIN w14.Products p ON p.product_id=d.product_id
 WHERE o.paid_at>='20260703' AND o.paid_at<'20260704'
 AND o.status IN ('paid','partially_refunded','refunded')
 GROUP BY p.model_provider,d.product_id,p.name
), ranked AS (
 SELECT *,DENSE_RANK() OVER(PARTITION BY model_provider ORDER BY sales_quantity DESC) AS rank_in_provider
 FROM sales
)
SELECT model_provider,product_id,name,sales_quantity FROM ranked
 WHERE rank_in_provider=1 ORDER BY model_provider,product_id;
-- Q14
WITH ranked AS (
 SELECT d.product_id,o.order_id,o.paid_at,
 ROW_NUMBER() OVER(PARTITION BY d.product_id ORDER BY o.paid_at DESC,o.order_id DESC) AS latest
 FROM w14.OrderDetails d JOIN w14.Orders o ON d.order_id=o.order_id
 WHERE o.paid_at>='20260701' AND o.paid_at<'20260901'
 AND o.status IN ('paid','partially_refunded','refunded')
)
SELECT product_id,order_id,paid_at FROM ranked WHERE latest=1 ORDER BY product_id;
