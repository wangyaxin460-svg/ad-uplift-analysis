-- REAL historical records, retain original treatment assignment.
SELECT treatment,COUNT(*) AS records,SUM(conversion) AS conversions,
AVG(1.0*conversion) AS conversion_rate,SUM(visit) AS visits,
AVG(1.0*visit) AS visit_rate,SUM(exposure) AS exposures
FROM historical_users GROUP BY treatment ORDER BY treatment;