-- Load the raw export into one clean table with typed, snake_case columns.
-- {csv_path} is filled in by readout.py.
CREATE OR REPLACE TABLE events AS
SELECT
    "user id"           AS user_id,
    "test group"        AS grp,          -- 'ad' = treatment, 'psa' = control
    CASE WHEN converted THEN 1 ELSE 0 END AS converted,
    "total ads"         AS total_ads,    -- post-treatment exposure, not randomised
    "most ads day"      AS top_day,
    "most ads hour"     AS top_hour
FROM read_csv('{csv_path}', header = true, types = {{'converted': 'BOOLEAN'}});
