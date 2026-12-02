SELECT
    treatment,
    COUNT(*) AS records,
    SUM(conversion) AS conversions,
    AVG(CAST(conversion AS REAL)) AS conversion_rate,
    SUM(visit) AS visits,
    AVG(CAST(visit AS REAL)) AS visit_rate,
    SUM(exposure) AS exposures,
    AVG(CAST(exposure AS REAL)) AS exposure_rate
FROM train_users
GROUP BY treatment
ORDER BY treatment;