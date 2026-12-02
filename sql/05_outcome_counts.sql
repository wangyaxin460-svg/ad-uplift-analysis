SELECT
    treatment,
    COUNT(*) AS n,
    SUM(conversion) AS conversions,
    SUM(visit) AS visits
FROM train_users
GROUP BY treatment
ORDER BY treatment;