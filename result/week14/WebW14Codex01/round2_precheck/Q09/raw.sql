SELECT a.provider, SUM(CONVERT(bigint, u.tokens_used)) AS customer_tokens,
       SUM(CONVERT(bigint, u.upstream_tokens_consumed)) AS upstream_tokens
FROM w14.TokenUsageLogs AS u
JOIN w14.UpstreamAccount AS a ON a.account_id = u.account_id
WHERE u.used_at >= '20260701' AND u.used_at < '20260901'
GROUP BY a.provider
ORDER BY a.provider;