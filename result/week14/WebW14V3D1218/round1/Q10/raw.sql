SELECT payout_state,
       COUNT_BIG(*) AS refund_order_count,
       SUM(refund_amount) AS total_refund_amount
FROM w14.RefundLedger
WHERE requested_at >= '20260701'
  AND requested_at < '21000101'
  AND payout_state IN ('awaiting_transfer', 'settled')
GROUP BY payout_state
ORDER BY payout_state ASC;