-- Primary metric: conversion rate by arm.
SELECT
    grp,
    COUNT(*)                         AS users,
    SUM(converted)                   AS conversions,
    AVG(converted)                   AS conversion_rate,
    AVG(total_ads)                   AS mean_ads_seen,
    MEDIAN(total_ads)                AS median_ads_seen
FROM events
GROUP BY grp
ORDER BY grp;
