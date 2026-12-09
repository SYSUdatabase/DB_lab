SELECT 
  r.payout_state AS status,
  COUNT(DISTINCT r.order_id) AS refund_orders,
  SUM(r.refund_amount) AS total_refund_amount
FROM w14.RefundLedger r
WHERE r.requested_at >= '2026-07-01 00:00:00'
  AND r.requested_at < '2100-01-01 00:00:00'
  AND r.payout_state IN ('awaiting_transfer', 'settled')
GROUP BY r.payout_state
ORDER BY r.payout_state ASC