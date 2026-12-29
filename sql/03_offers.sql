-- One row per usable offer, with the wage level it reaches and the group it belongs to.
CREATE OR REPLACE TABLE offers AS
WITH ok AS (
  SELECT *, year(received) AS yr, month(received) AS mo,
    -- $1 tolerance: DOL rounds hourly wages to yearly ones
    CASE WHEN offer + 1 >= c4 THEN 4 WHEN offer + 1 >= c3 THEN 3 WHEN offer + 1 >= c2 THEN 2 ELSE 1 END AS level,
    (tbl = 'EDC' OR naics LIKE '6113%') AS likely_exempt
  FROM matched
  WHERE verified AND full_time AND c1 < c2 AND c2 < c3 AND c3 < c4
    AND offer >= required_wage - 1 AND offer < 1000000
)
SELECT *, [c1, c2, c3, c4][level] AS cutoff, [c2, c3, c4, NULL][level] AS next_cutoff,
  level > required_level AS reached,
  CASE
    WHEN n_new > 0 AND n_cont = 0 AND n_change = 0 AND n_amend = 0 AND NOT likely_exempt
         AND mo BETWEEN 4 AND 6 AND month(begins) IN (9, 10) AND year(begins) = yr THEN 'cap'
    WHEN n_new > 0 AND n_cont = 0 AND n_change = 0 AND n_amend = 0 AND likely_exempt
         AND mo BETWEEN 1 AND 6 THEN 'exempt'
    WHEN n_new = 0 AND n_cont > 0 AND mo BETWEEN 4 AND 6 THEN 'extension'
    WHEN n_new = 0 AND n_change > 0 AND mo BETWEEN 4 AND 6 THEN 'change'
  END AS grp
FROM ok;
