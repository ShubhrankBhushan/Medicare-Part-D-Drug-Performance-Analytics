-- Run against outputs/cms_partd.sqlite, created by src/analyze_exports.py.
-- A: Aggregate annual reported activity.
SELECT year, COUNT(*) AS reported_drugs, SUM(claims) AS claims,
       ROUND(SUM(spending_usd), 2) AS gross_spending_usd,
       ROUND(SUM(spending_usd) / NULLIF(SUM(claims), 0), 2) AS spending_per_claim
FROM drug_year GROUP BY year ORDER BY year;

-- B: Top spenders, preserving the full drug identity.
SELECT d.brand_name, d.generic_name, f.claims, f.spending_usd,
       ROUND(f.spending_usd / NULLIF(f.claims, 0), 2) AS spending_per_claim
FROM drug_year f JOIN drugs d ON f.drug_id = d.drug_id
WHERE f.year = 2024 AND f.spending_usd IS NOT NULL
ORDER BY f.spending_usd DESC, f.drug_id LIMIT 10;

-- C: CTE + LAG: compare only consecutive years with a positive denominator.
WITH history AS (
 SELECT *, LAG(year) OVER (PARTITION BY drug_id ORDER BY year) AS previous_year,
 LAG(claims) OVER (PARTITION BY drug_id ORDER BY year) AS previous_claims
 FROM drug_year
)
SELECT drug_id, year, claims,
 CASE WHEN previous_year = year - 1 AND previous_claims > 0
 THEN 100.0 * (1.0 * claims / previous_claims - 1) END AS claims_yoy_pct
FROM history ORDER BY drug_id, year;

-- D: Window SUM and DENSE_RANK; share denominator is reported spending in that year.
SELECT d.brand_name, d.generic_name, f.year, f.spending_usd,
 100.0 * f.spending_usd / NULLIF(SUM(f.spending_usd) OVER (PARTITION BY f.year), 0) AS share_pct,
 DENSE_RANK() OVER (PARTITION BY f.year ORDER BY f.spending_usd DESC) AS spending_rank
FROM drug_year f JOIN drugs d ON d.drug_id = f.drug_id
WHERE f.spending_usd IS NOT NULL ORDER BY f.year, spending_rank;

-- E: Data quality. First two queries should return no rows; foreign_key_check is empty on success.
SELECT drug_id, year, COUNT(*) FROM drug_year GROUP BY drug_id, year HAVING COUNT(*) > 1;
SELECT f.drug_id FROM drug_year f LEFT JOIN drugs d ON d.drug_id=f.drug_id WHERE d.drug_id IS NULL;
SELECT COUNT(*) - COUNT(beneficiaries) AS missing_beneficiary_rows FROM drug_year;
PRAGMA foreign_key_check;
