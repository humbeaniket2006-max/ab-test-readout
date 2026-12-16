-- Conversion by number of ads seen. Exposure happens after assignment,
-- so this is descriptive (dose-response), not a causal effect.
WITH b AS (
    SELECT *,
        CASE
            WHEN total_ads < 10  THEN '01-09'
            WHEN total_ads < 20  THEN '10-19'
            WHEN total_ads < 50  THEN '20-49'
            WHEN total_ads < 100 THEN '50-99'
            ELSE '100+'
        END AS ads_bucket,
        CASE
            WHEN total_ads < 10  THEN 1
            WHEN total_ads < 20  THEN 2
            WHEN total_ads < 50  THEN 3
            WHEN total_ads < 100 THEN 4
            ELSE 5
        END AS bucket_order
    FROM events
)
SELECT
    ads_bucket,
    grp,
    COUNT(*)        AS users,
    SUM(converted)  AS conversions,
    AVG(converted)  AS conversion_rate
FROM b
GROUP BY ads_bucket, bucket_order, grp
ORDER BY bucket_order, grp;
