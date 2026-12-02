WITH group_rates AS (
    SELECT
        treatment,
        AVG(CAST(conversion AS REAL)) AS conversion_rate
    FROM train_users
    GROUP BY treatment
),
rates_wide AS (
    SELECT
        MAX(
            CASE WHEN treatment = 0 THEN conversion_rate END
        ) AS control_rate,
        MAX(
            CASE WHEN treatment = 1 THEN conversion_rate END
        ) AS treated_rate
    FROM group_rates
)
SELECT
    control_rate,
    treated_rate,
    treated_rate - control_rate AS absolute_lift,
    100.0 * (treated_rate - control_rate) AS lift_percentage_points,
    (treated_rate - control_rate)
        / NULLIF(control_rate, 0) AS relative_lift
FROM rates_wide;