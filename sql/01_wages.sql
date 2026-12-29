-- Official OFLC/OEWS wage tables, one row per wage year x table x area x occupation.
-- ALC = all industries. EDC = the separate table for universities and affiliated research (ACWIA).
-- Levels are hourly except for a few occupations that are quoted per year (values over 1,000).
CREATE OR REPLACE TABLE oews AS
WITH raw AS (
  SELECT regexp_extract(filename, 'wages/(\d{4}-\d{2})/', 1) AS wage_year, 'ALC' AS tbl,
         Area, SocCode, GeoLvl, Level1, Level2, Level3, Level4
  FROM read_csv('data/wages/*/ALC_Export.csv', all_varchar = true, filename = true, union_by_name = true)
  UNION ALL
  SELECT regexp_extract(filename, 'wages/(\d{4}-\d{2})/', 1), 'EDC',
         Area, SocCode, GeoLvl, Level1, Level2, Level3, Level4
  FROM read_csv('data/wages/*/EDC_Export.csv', all_varchar = true, filename = true, union_by_name = true)
)
SELECT wage_year, tbl, trim(Area) AS area, SocCode AS soc, try_cast(GeoLvl AS INT) AS geo_level,
       (try_cast(Level1 AS DOUBLE) > 1000) AS annual_only,
       round(try_cast(Level1 AS DOUBLE) * CASE WHEN try_cast(Level1 AS DOUBLE) > 1000 THEN 1 ELSE 2080 END, 2) AS l1,
       round(try_cast(Level2 AS DOUBLE) * CASE WHEN try_cast(Level1 AS DOUBLE) > 1000 THEN 1 ELSE 2080 END, 2) AS l2,
       round(try_cast(Level3 AS DOUBLE) * CASE WHEN try_cast(Level1 AS DOUBLE) > 1000 THEN 1 ELSE 2080 END, 2) AS l3,
       round(try_cast(Level4 AS DOUBLE) * CASE WHEN try_cast(Level1 AS DOUBLE) > 1000 THEN 1 ELSE 2080 END, 2) AS l4
FROM raw;

-- County (or New England town) to wage area. Names are cleaned the same way on both sides of the join.
-- Independent cities keep the word CITY so that Richmond city and Richmond County, VA stay apart.
CREATE OR REPLACE MACRO clean_county(s) AS
  regexp_replace(regexp_replace(regexp_replace(replace(upper(strip_accents(s)), '.', ''),
    '\b(COUNTY|PARISH|CITY AND BOROUGH|BOROUGH|CENSUS AREA|MUNICIPALITY|MUNICIPIO|PLANNING REGION)\b', ' ', 'g'),
    '^\s*SAINT\b', 'ST'), '[^A-Z0-9]+', '', 'g');
CREATE OR REPLACE MACRO clean_town(s) AS
  regexp_replace(regexp_replace(upper(strip_accents(s)), '\s+(TOWN|CITY|PLANTATION|GORE|GRANT|TOWNSHIP|UT)\s*$', ''), '[^A-Z0-9]+', '', 'g');

CREATE OR REPLACE TABLE geo_raw AS
SELECT DISTINCT regexp_extract(filename, 'wages/(\d{4}-\d{2})/', 1) AS wage_year, trim(Area) AS area,
       AreaName AS area_name, StateAb AS state, CountyTownName AS place
FROM read_csv('data/wages/*/Geography.csv', all_varchar = true, filename = true, union_by_name = true);

-- A place name that maps to two areas in the same state is dropped, never guessed.
CREATE OR REPLACE TABLE geo AS
SELECT wage_year, state, clean_county(place) AS place_key, 'county' AS how,
       any_value(area) AS area, any_value(area_name) AS area_name
FROM geo_raw GROUP BY 1, 2, 3 HAVING count(DISTINCT area) = 1
UNION ALL
SELECT wage_year, state, clean_town(place), 'town', any_value(area), any_value(area_name)
FROM geo_raw WHERE state IN ('CT', 'MA', 'ME', 'NH', 'RI', 'VT') AND wage_year < '2025-26'
GROUP BY 1, 2, 3 HAVING count(DISTINCT area) = 1;
