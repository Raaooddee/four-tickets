-- Clean filings: one row per case, certified H-1B, typed fields, matched to the official wage table.
-- Parameter: files are read from data/parquet/lca_*.parquet (set by the variable lca_glob).
CREATE OR REPLACE MACRO annualize(x, unit) AS
  try_cast(replace(replace(x, ',', ''), '$', '') AS DOUBLE)
  * CASE upper(unit) WHEN 'YEAR' THEN 1 WHEN 'HOUR' THEN 2080 WHEN 'WEEK' THEN 52
                     WHEN 'BI-WEEKLY' THEN 26 WHEN 'MONTH' THEN 12 END;
-- DOL workbooks store dates as Excel serial numbers in some files and as text in others.
CREATE OR REPLACE MACRO to_date(x) AS
  CASE WHEN try_cast(x AS DOUBLE) IS NOT NULL THEN DATE '1899-12-30' + CAST(floor(try_cast(x AS DOUBLE)) AS INT)
       ELSE coalesce(try_cast(left(x, 10) AS DATE), try_strptime(x, '%m/%d/%Y')::DATE) END;
CREATE OR REPLACE MACRO n0(x) AS coalesce(try_cast(try_cast(x AS DOUBLE) AS INT), 0);

CREATE OR REPLACE TABLE lca AS
WITH latest AS (
  SELECT *, row_number() OVER (PARTITION BY CASE_NUMBER ORDER BY SOURCE_FILE DESC, SOURCE_ROW DESC) AS rn
  FROM read_parquet(getvariable('lca_glob'), union_by_name = true)
)
SELECT
  CASE_NUMBER AS case_number, SOURCE_FILE AS source_file, SOURCE_ROW AS source_row,
  to_date(RECEIVED_DATE) AS received, to_date(BEGIN_DATE) AS begins,
  left(trim(SOC_CODE), 7) AS soc, JOB_TITLE AS job_title,
  n0(TOTAL_WORKER_POSITIONS) AS workers, n0(NEW_EMPLOYMENT) AS n_new, n0(CONTINUED_EMPLOYMENT) AS n_cont,
  n0(CHANGE_PREVIOUS_EMPLOYMENT) + n0(AMENDED_PETITION) AS n_amend, n0(CHANGE_EMPLOYER) AS n_change,
  n0(NEW_CONCURRENT_EMPLOYMENT) AS n_concurrent,
  upper(FULL_TIME_POSITION) = 'Y' OR upper(FULL_TIME_POSITION) = 'YES' AS full_time,
  regexp_replace(regexp_replace(upper(EMPLOYER_NAME), '[^A-Z0-9 ]', '', 'g'),
    '\s+(INC|LLC|LLP|LP|CORP|CORPORATION|LTD|LIMITED|CO|COMPANY|PC|PLLC|INCORPORATED)\s*$', '') AS employer,
  left(NAICS_CODE, 6) AS naics, left(upper(H_1B_DEPENDENT), 1) = 'Y' AS h1b_dependent,
  left(upper(SECONDARY_ENTITY), 1) = 'Y' AS third_party_site,
  CASE WHEN length(trim(WORKSITE_STATE)) = 2 THEN upper(trim(WORKSITE_STATE)) END AS state,
  WORKSITE_COUNTY AS county, WORKSITE_CITY AS city, left(trim(WORKSITE_POSTAL_CODE), 5) AS zip,
  greatest(n0(TOTAL_WORKSITE_LOCATIONS), 1) AS n_sites,
  annualize(WAGE_RATE_OF_PAY_FROM, WAGE_UNIT_OF_PAY) AS offer,
  upper(WAGE_UNIT_OF_PAY) AS offer_unit,
  annualize(PREVAILING_WAGE, PW_UNIT_OF_PAY) AS required_wage,
  CASE upper(trim(PW_WAGE_LEVEL)) WHEN 'I' THEN 1 WHEN 'II' THEN 2 WHEN 'III' THEN 3 WHEN 'IV' THEN 4 END AS required_level,
  regexp_extract(PW_OES_YEAR, '(20\d\d)', 1) || '-' || right((try_cast(regexp_extract(PW_OES_YEAR, '(20\d\d)', 1) AS INT) + 1)::VARCHAR, 2) AS wage_year
FROM latest
WHERE rn = 1 AND upper(CASE_STATUS) = 'CERTIFIED' AND VISA_CLASS = 'H-1B';

-- DOL left worksite county blank in most FY2025 Q4 and FY2026 Q1 rows. Fill it with the county most
-- often reported for the same ZIP in other filings. The wage check below catches a wrong fill.
CREATE OR REPLACE TABLE zip_county AS
SELECT zip, state, mode(county) AS county FROM lca WHERE county IS NOT NULL AND received >= DATE '2024-07-01' GROUP BY 1, 2;

-- Match worksite to wage area, then to the wage table.
CREATE OR REPLACE TABLE matched AS
WITH src AS (
  SELECT l.* REPLACE (coalesce(l.county, z.county) AS county), l.county IS NULL AS county_filled
  FROM lca l LEFT JOIN zip_county z USING (zip, state)
), place AS (
  SELECT l.*, coalesce(g1.area, g2.area, g3.area) AS area
  FROM src l
  LEFT JOIN geo g1 ON g1.wage_year = l.wage_year AND g1.state = l.state AND g1.how = 'county' AND g1.place_key = clean_county(l.county)
  LEFT JOIN geo g2 ON g2.wage_year = l.wage_year AND g2.state = l.state AND g2.how = 'county' AND g2.place_key = clean_county(l.county) || 'CITY'
  LEFT JOIN geo g3 ON g3.wage_year = l.wage_year AND g3.state = l.state AND g3.how = 'town' AND g3.place_key = clean_town(l.city)
), j AS (
  SELECT p.*, a.l1 AS a1, a.l2 AS a2, a.l3 AS a3, a.l4 AS a4, e.l1 AS e1, e.l2 AS e2, e.l3 AS e3, e.l4 AS e4,
         abs(p.required_wage - [a.l1, a.l2, a.l3, a.l4][p.required_level]) <= 1.01 AS ok_a,
         abs(p.required_wage - [e.l1, e.l2, e.l3, e.l4][p.required_level]) <= 1.01 AS ok_e
  FROM place p
  LEFT JOIN oews a ON a.wage_year = p.wage_year AND a.tbl = 'ALC' AND a.area = p.area AND a.soc = p.soc
  LEFT JOIN oews e ON e.wage_year = p.wage_year AND e.tbl = 'EDC' AND e.area = p.area AND e.soc = p.soc
)
SELECT * EXCLUDE (a1, a2, a3, a4, e1, e2, e3, e4, ok_a, ok_e),
  CASE WHEN ok_a THEN 'ALC' WHEN ok_e THEN 'EDC' END AS tbl,
  -- verified = the wage the employer reported for its required level equals the official table value
  coalesce(ok_a OR ok_e, false) AS verified,
  CASE WHEN coalesce(ok_e AND NOT coalesce(ok_a, false), false) THEN e1 ELSE a1 END AS c1,
  CASE WHEN coalesce(ok_e AND NOT coalesce(ok_a, false), false) THEN e2 ELSE a2 END AS c2,
  CASE WHEN coalesce(ok_e AND NOT coalesce(ok_a, false), false) THEN e3 ELSE a3 END AS c3,
  CASE WHEN coalesce(ok_e AND NOT coalesce(ok_a, false), false) THEN e4 ELSE a4 END AS c4
FROM j;
