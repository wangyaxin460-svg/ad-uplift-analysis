SELECT 'f0' AS feature,treatment,COUNT(*) AS n,AVG(f0) AS mean_value,AVG(f0*f0) AS mean_square FROM train_users GROUP BY treatment
UNION ALL
SELECT 'f1' AS feature,treatment,COUNT(*) AS n,AVG(f1) AS mean_value,AVG(f1*f1) AS mean_square FROM train_users GROUP BY treatment
UNION ALL
SELECT 'f2' AS feature,treatment,COUNT(*) AS n,AVG(f2) AS mean_value,AVG(f2*f2) AS mean_square FROM train_users GROUP BY treatment
UNION ALL
SELECT 'f3' AS feature,treatment,COUNT(*) AS n,AVG(f3) AS mean_value,AVG(f3*f3) AS mean_square FROM train_users GROUP BY treatment
UNION ALL
SELECT 'f4' AS feature,treatment,COUNT(*) AS n,AVG(f4) AS mean_value,AVG(f4*f4) AS mean_square FROM train_users GROUP BY treatment
UNION ALL
SELECT 'f5' AS feature,treatment,COUNT(*) AS n,AVG(f5) AS mean_value,AVG(f5*f5) AS mean_square FROM train_users GROUP BY treatment
UNION ALL
SELECT 'f6' AS feature,treatment,COUNT(*) AS n,AVG(f6) AS mean_value,AVG(f6*f6) AS mean_square FROM train_users GROUP BY treatment
UNION ALL
SELECT 'f7' AS feature,treatment,COUNT(*) AS n,AVG(f7) AS mean_value,AVG(f7*f7) AS mean_square FROM train_users GROUP BY treatment
UNION ALL
SELECT 'f8' AS feature,treatment,COUNT(*) AS n,AVG(f8) AS mean_value,AVG(f8*f8) AS mean_square FROM train_users GROUP BY treatment
UNION ALL
SELECT 'f9' AS feature,treatment,COUNT(*) AS n,AVG(f9) AS mean_value,AVG(f9*f9) AS mean_square FROM train_users GROUP BY treatment
UNION ALL
SELECT 'f10' AS feature,treatment,COUNT(*) AS n,AVG(f10) AS mean_value,AVG(f10*f10) AS mean_square FROM train_users GROUP BY treatment
UNION ALL
SELECT 'f11' AS feature,treatment,COUNT(*) AS n,AVG(f11) AS mean_value,AVG(f11*f11) AS mean_square FROM train_users GROUP BY treatment