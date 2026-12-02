-- Non-temporal reach funnel, NOT page-view/cart/payment events.
WITH counts AS (
 SELECT treatment, COUNT(*) AS entrants,
 SUM(CASE WHEN visit=1 THEN 1 ELSE 0 END) AS visitors,
 SUM(CASE WHEN visit=1 AND conversion=1 THEN 1 ELSE 0 END) AS converters,
 SUM(CASE WHEN visit=0 AND conversion=1 THEN 1 ELSE 0 END) AS conversion_without_visit,
 SUM(CASE WHEN exposure=0 AND conversion=1 THEN 1 ELSE 0 END) AS conversion_without_exposure
 FROM funnel_users GROUP BY treatment
)
SELECT *, entrants-visitors AS no_visit_records,
 visitors-converters AS visit_without_conversion,
 1.0*visitors/NULLIF(entrants,0) AS visit_rate,
 1.0*converters/NULLIF(visitors,0) AS conversion_given_visit,
 1.0*converters/NULLIF(entrants,0) AS overall_conversion_rate
FROM counts ORDER BY treatment;