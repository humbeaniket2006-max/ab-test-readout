-- Data quality gate. The readout stops if any check fails.
SELECT
    COUNT(*)                                    AS n_rows,
    COUNT(DISTINCT user_id)                     AS n_users,
    COUNT(*) - COUNT(DISTINCT user_id)          AS duplicate_users,
    COUNT(*) FILTER (WHERE grp IS NULL OR converted IS NULL) AS null_key_fields,
    COUNT(*) FILTER (WHERE grp NOT IN ('ad', 'psa'))         AS unknown_groups,
    COUNT(*) FILTER (WHERE total_ads < 1)                    AS non_positive_exposure
FROM events;
