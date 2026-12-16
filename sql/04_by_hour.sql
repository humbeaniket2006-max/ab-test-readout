-- Conversion by arm for each user's peak-exposure hour.
SELECT
    top_hour,
    grp,
    COUNT(*)        AS users,
    SUM(converted)  AS conversions,
    AVG(converted)  AS conversion_rate
FROM events
GROUP BY top_hour, grp
ORDER BY top_hour, grp;
