SELECT r.payout_state, COUNT_BIG(*) AS refund_count,
       SUM(r.refund_amount) AS total_refund
FROM w14.RefundLedger AS r
WHERE r.requested_at >= '20260701' AND r.requested_at < '21000101'
  AND r.payout_state IN ('awaiting_transfer', 'settled')
GROUP BY r.payout_state
ORDER BY r.payout_state;