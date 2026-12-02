WITH joined AS (
 SELECT o.*, s.p1, s.uplift_score FROM outcomes o
 JOIN scores s ON o.sample_row_id=s.sample_row_id
), ranked AS (
 SELECT *, ROW_NUMBER() OVER(ORDER BY p1 DESC,sample_row_id) AS propensity_rank,
 ROW_NUMBER() OVER(ORDER BY uplift_score DESC,sample_row_id) AS uplift_rank
 FROM joined
) SELECT * FROM ranked ORDER BY sample_row_id;