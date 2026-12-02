-- Execute ranking first, then aggregate Python-materialized membership.
WITH j AS (
 SELECT o.*,s.p1,s.uplift_score FROM outcomes o
 JOIN scores s ON o.sample_row_id=s.sample_row_id
)
SELECT *,ROW_NUMBER() OVER(ORDER BY p1 DESC,sample_row_id) AS p_rank,
 ROW_NUMBER() OVER(ORDER BY uplift_score DESC,sample_row_id) AS u_rank
FROM j ORDER BY sample_row_id;
SELECT analysis,strategy,segment,treatment,COUNT(*) AS records,
 SUM(conversion) AS conversions,AVG(1.0*conversion) AS conversion_rate
 FROM segment_members GROUP BY analysis,strategy,segment,treatment
 ORDER BY analysis,strategy,segment,treatment;