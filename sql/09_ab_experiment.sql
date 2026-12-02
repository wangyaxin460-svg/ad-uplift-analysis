-- SYNTHETIC records; primary analysis includes every randomized user (ITT).
SELECT arm,COUNT(*) AS users,COUNT(DISTINCT user_id) AS unique_users,
 SUM(conversion) AS conversions,AVG(1.0*conversion) AS conversion_rate
FROM ab_users GROUP BY arm ORDER BY arm;