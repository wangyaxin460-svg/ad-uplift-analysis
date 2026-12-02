SELECT strategy,coverage,treatment,COUNT(*) AS records,
 SUM(conversion) AS conversions,AVG(1.0*conversion) AS conversion_rate
 FROM selected GROUP BY strategy,coverage,treatment ORDER BY strategy,coverage,treatment;