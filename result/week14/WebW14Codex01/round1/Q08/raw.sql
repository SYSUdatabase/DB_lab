SELECT a.account_id, a.provider, i.current_quota, a.safety_threshold
FROM w14.Inventory AS i
INNER JOIN w14.UpstreamAccount AS a ON a.account_id = i.account_id
WHERE a.status = 'active'
  AND a.created_at <= '2026-08-31T23:59:59'
  AND (a.expires_at IS NULL OR a.expires_at > '2026-08-31T23:59:59')
  AND i.current_quota < a.safety_threshold
ORDER BY a.account_id ASC;