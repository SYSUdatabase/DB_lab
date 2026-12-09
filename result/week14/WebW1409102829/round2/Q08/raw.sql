SELECT 
  u.account_id,
  u.provider,
  i.current_quota,
  u.safety_threshold
FROM 
  w14.UpstreamAccount u
  INNER JOIN w14.Inventory i ON u.account_id = i.account_id
WHERE 
  u.status = 'active'
  AND u.created_at <= '2026-08-31 23:59:59'
  AND (u.expires_at IS NULL OR u.expires_at > '2026-08-31 23:59:59')
  AND i.current_quota < u.safety_threshold
ORDER BY u.account_id ASC