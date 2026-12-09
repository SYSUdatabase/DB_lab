SELECT a.provider,
       SUM(CAST(l.tokens_used AS bigint)) AS total_customer_tokens,
       SUM(CAST(l.upstream_tokens_consumed AS bigint)) AS total_upstream_tokens
FROM w14.TokenUsageLogs AS l
INNER JOIN w14.UpstreamAccount AS a ON a.account_id = l.account_id
WHERE l.used_at >= '20260701'
  AND l.used_at < '20260901'
GROUP BY a.provider
ORDER BY a.provider ASC;