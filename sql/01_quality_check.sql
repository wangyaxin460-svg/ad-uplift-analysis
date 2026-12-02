SELECT
    COUNT(*) AS row_count,
    COUNT(DISTINCT sample_row_id) AS unique_row_ids,
    SUM(CASE WHEN treatment = 0 THEN 1 ELSE 0 END) AS control_rows,
    SUM(CASE WHEN treatment = 1 THEN 1 ELSE 0 END) AS treated_rows,
    SUM(
        CASE
            WHEN treatment IS NULL OR treatment NOT IN (0, 1)
            THEN 1 ELSE 0
        END
    ) AS invalid_treatment
FROM train_users;