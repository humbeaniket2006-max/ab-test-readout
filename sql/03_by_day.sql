-- Conversion by arm for each user's peak-exposure day (for the segment check).
SELECT
    top_day,
    grp,
    COUNT(*)        AS users,
    SUM(converted)  AS conversions,
    AVG(converted)  AS conversion_rate
FROM events
GROUP BY top_day, grp
ORDER BY CASE top_day
    WHEN 'Monday' THEN 1 WHEN 'Tuesday' THEN 2 WHEN 'Wednesday' THEN 3
    WHEN 'Thursday' THEN 4 WHEN 'Friday' THEN 5 WHEN 'Saturday' THEN 6 ELSE 7 END, grp;
