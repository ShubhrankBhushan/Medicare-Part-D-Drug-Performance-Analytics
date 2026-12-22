# Medicare Part D Drug Performance Analytics

**SQL · SQLite · Python · pandas · NumPy · Power BI · Power Query · DAX**

A portfolio case study of reported US Medicare Part D drug spending and prescription activity, 2020–2024.

## Business question
Which drugs account for the most reported gross spending, how does that ranking differ from prescription volume, and which drugs merit further investigation based on claims growth and spending per claim?

## Results from my Colab and Power BI run
| 2024 measure | Result |
|---|---:|
| Reported gross spending | Approximately $288.67 billion |
| Prescription claims | 1,711,657,015 |
| Reported drug identities | 3,625 |
| Aggregate spending per claim | Approximately $168.65 |

These results were checked in the executed notebook and dashboard during project development. The underlying model contains 16,192 reported drug-year observations. Counts refer to this source snapshot and its reporting coverage.

## Three findings
1. **Spending and volume identify different priorities.** Eliquis led 2024 spending at approximately $20.77 billion; atorvastatin calcium led claims with 73,349,032. Ranking by either metric alone gives an incomplete view.
2. **Eliquis claims rose 13.52% in 2024.** Its spending per claim changed from approximately $862.14 to $863.42. In these records, spending growth accompanied higher claim volume with comparatively little change in spending per claim. This does not establish why utilization changed.
3. **Comparable data matters for segmentation.** 2,922 drugs met the comparison rules; 703 were labeled insufficient comparable data. The eligible group's median 2024 spending per claim was approximately $290.70.

A practical next investigation would compare the largest spenders' claims trends and coverage changes, then obtain appropriate rebate, formulary, treatment and competitive information before recommending a commercial action.

## Dashboard
Upload the overview and trend screenshots to `dashboard/` with the filenames below. Once uploaded, these links show the report without requiring Power BI Desktop.

[2024 overview](dashboard/overview.png) · [2020–2024 trends](dashboard/trends.png)

<!-- After both screenshots exist, replace the links above with:
![2024 overview](dashboard/overview.png)
![2020–2024 trends](dashboard/trends.png)
-->

## Skills and evidence
| Skill | Evidence |
|---|---|
| Data cleaning and reshaping | Executed notebook: source schema checks, numeric conversion, wide-to-long transformation, missing-value handling |
| Relational data modeling | Drug dimension; drug-year fact table; primary and foreign keys; one-to-many relationship |
| SQL | `sql/analytics.sql`: joins, grouping, sorting, safe division, CTEs, window functions and integrity checks |
| Python / pandas | `src/analyze_exports.py`: validated joins, grouped year comparisons, KPI calculations and reproducible segment rules |
| Power BI / Power Query / DAX | Dashboard file and screenshots: relationships, segment merge, filter-responsive measures, cards and trends |
| Analytical judgment | Defined denominators, avoided manufacturer double counting, retained missing observations, documented limitations |

The SQL CTE/window queries and command-line Python script are newly added portfolio extensions. They have been checked on a small synthetic fixture; run them on the real exports before describing their results as validated. The completed Colab analysis supplies the reported project results above.

## Data model and definitions
- `drugs`: one row per `(brand_name, generic_name)` identity, keyed by `drug_id`.
- `drug_year`: one row per drug and year, keyed by `(drug_id, year)`.
- Use only manufacturer `Overall` rows when constructing these tables, to avoid adding subtotals to manufacturer rows.
- Claims represent prescription fills, including refills; they are not distinct patients.
- Beneficiary counts are drug-specific and must not be summed to estimate unique people across drugs.
- Spending per claim is `SUM(spending_usd) / SUM(claims)` for aggregate cards, not an unweighted mean of drug ratios.

## Segmentation rules
For 2024, require at least 100 claims in both 2023 and 2024 and complete comparison measures. Positive claims growth is rising; zero or negative growth is flat/falling. Spending per claim above the eligible group's median is higher; the remainder is lower.

| Segment | Drug count |
|---|---:|
| Rising claims / Lower spending per claim | 851 |
| Rising claims / Higher spending per claim | 786 |
| Flat/falling claims / Higher spending per claim | 675 |
| Flat/falling claims / Lower spending per claim | 610 |
| Insufficient comparable data | 703 |

These are analyst-defined rules, not a fitted clustering or classification model. The labels describe 2024 relative to 2023. A segment merged into the drug dimension must be labeled as a 2024 cohort when viewing earlier years.

## Reproduce
1. Open the executed notebook in `notebooks/` using Google Colab and run its source-loading and preparation cells with the documented release.
2. Export `drug_dimension.csv`, `drug_year_fact.csv`, and `drug_segments_2024.csv` into `data/`.
3. Install `requirements.txt`, then run `python src/analyze_exports.py --data-dir data --output-dir outputs`.
4. Inspect the printed row counts and compare `outputs/annual_totals.csv` and `outputs/segments_2024.csv` with the notebook. The script creates `outputs/cms_partd.sqlite`; run the queries in `sql/analytics.sql` against it.
5. Open the dashboard file in Power BI Desktop. Update CSV source locations to your local `data/` folder and refresh. Verify the four 2024 measures against the results above.

The exact package versions used by the script are written to `outputs/run_environment.json`. The requirements file gives dependencies, not a historical environment lock.

## Sources and limitations
- Original provider: [CMS Medicare Part D Spending by Drug](https://data.cms.gov/summary-statistics-on-use-and-payments/medicare-medicaid-spending-by-drug/medicare-part-d-spending-by-drug).
- Download/transformation source used in this run: [DataHub mirror](https://datahub.io/core/medicare-part-d-drug-spending).
- This analysis covers reported spending rows in the 2020–2024 release. Missing or unreported spending is not zero; coverage changes between years. Retain your downloaded source snapshot and record its retrieval date.
- Gross spending is before undisclosed rebates and is not net manufacturer revenue or the entire pharmaceutical market.
- The reported brand-name field is not a validated brand/generic classification. There is no patient, state, provider or promotional-campaign dataset in this analysis.
- Five annual observations per continuously reported drug do not support strong forecasting claims. No campaign ROI, causal effects or production forecasts were established.

## Project status and learning context
The analytics notebook and dashboard were built through guided, AI-assisted development and checked against displayed outputs. This repository documents the work and its assumptions. Course completion and independent proficiency should be demonstrated separately through exercises, explanations and reproducible changes.

Logistic regression and random forest belong to the separate predictive-maintenance project; they were not used to create these drug segments.
