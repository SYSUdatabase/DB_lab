SELECT 
  u.provider AS supplier,
  SUM(t.tokens_used) AS customer_tokens_total,
  SUM(t.upstream_tokens_consumed) AS upstream_tokens_total
FROM w14.TokenUsageLogs t
JOIN w14.UpstreamAccount u ON t.account_id = u.account_id
WHERE t.used_at >= '2026-07-01 00:00:00' 
  AND t.used_at < '2026-09-01 00:00:00'
  AND u.status = 'active'
  AND u.expires_at IS NULL OR u.expires_at > '2026-09-01 00:00:00'
GROUP BY u.provider
ORDER BY u.provider ASC