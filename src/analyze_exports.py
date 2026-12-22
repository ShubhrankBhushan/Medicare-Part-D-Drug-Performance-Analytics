"""Rebuild analysis from REAL Colab exports. No web download or source substitution."""
import argparse
import json
import platform
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd


def analyze(data_dir, output_dir):
    dim = pd.read_csv(data_dir / 'drug_dimension.csv')
    fact = pd.read_csv(data_dir / 'drug_year_fact.csv')
    required = {'drug_id', 'year', 'spending_usd', 'claims', 'beneficiaries'}
    if not required.issubset(fact) or not {'drug_id', 'brand_name', 'generic_name'}.issubset(dim):
        raise ValueError('Unexpected export columns')
    if dim[['drug_id', 'brand_name', 'generic_name']].isna().any().any():
        raise ValueError('Missing dimension keys or names')
    if dim.drug_id.duplicated().any() or dim.duplicated(['brand_name', 'generic_name']).any():
        raise ValueError('Duplicate dimension identity')
    for name in required:
        fact[name] = pd.to_numeric(fact[name], errors='raise')
    for name in ['drug_id', 'year', 'claims', 'beneficiaries']:
        if (fact[name].dropna() % 1 != 0).any():
            raise ValueError(f'Non-integral {name}')
    if fact[['drug_id', 'year']].isna().any().any() or fact.duplicated(['drug_id', 'year']).any():
        raise ValueError('Missing or duplicate fact keys')
    if not fact.year.isin(range(2020, 2025)).all():
        raise ValueError('Expected 2020–2024 release')
    if not fact.drug_id.isin(dim.drug_id).all():
        raise ValueError('Fact contains orphan drug IDs')
    if (fact[['claims', 'spending_usd', 'beneficiaries']] < 0).any().any():
        raise ValueError('Negative measures')
    if np.isinf(fact.select_dtypes(include='number').to_numpy()).any():
        raise ValueError('Infinite input values')
    a = fact.merge(dim, on='drug_id', validate='many_to_one').sort_values(['drug_id', 'year'])
    a['spending_per_claim'] = a.spending_usd / a.claims.replace(0, np.nan)
    previous_year = a.groupby('drug_id').year.shift()
    for measure in ['claims', 'spending_usd']:
        previous = a.groupby('drug_id')[measure].shift()
        valid = previous_year.eq(a.year - 1) & previous.gt(0) & a[measure].notna()
        a[f'{measure}_yoy_pct'] = 100 * (a[measure] / previous.where(valid) - 1)
    total = a.groupby('year').spending_usd.transform('sum').replace(0, np.nan)
    a['spending_share_pct'] = 100 * a.spending_usd / total
    current = a.loc[a.year.eq(2024)].merge(
        a.loc[a.year.eq(2023), ['drug_id', 'claims']].rename(columns={'claims': 'claims_2023'}),
        on='drug_id', how='left', validate='one_to_one')
    eligible = current.claims.ge(100) & current.claims_2023.ge(100) & current.spending_usd.notna() & current.claims_yoy_pct.notna()
    median = current.loc[eligible, 'spending_per_claim'].median()
    current['segment'] = 'Insufficient comparable data'
    current.loc[eligible, 'segment'] = (
        np.where(current.loc[eligible, 'claims_yoy_pct'].gt(0), 'Rising', 'Flat/falling')
        + ' claims / ' + np.where(current.loc[eligible, 'spending_per_claim'].gt(median), 'Higher', 'Lower')
        + ' spending per claim')
    output_dir.mkdir(parents=True, exist_ok=True)
    # Replace derived tables only in the designated output database.
    with sqlite3.connect(output_dir / 'cms_partd.sqlite') as con:
        con.execute('PRAGMA foreign_keys=ON')
        con.executescript("""DROP TABLE IF EXISTS drug_year; DROP TABLE IF EXISTS drugs;
        CREATE TABLE drugs(drug_id INTEGER PRIMARY KEY, brand_name TEXT NOT NULL,
        generic_name TEXT NOT NULL, UNIQUE(brand_name,generic_name));
        CREATE TABLE drug_year(drug_id INTEGER NOT NULL REFERENCES drugs(drug_id),
        year INTEGER NOT NULL, spending_usd REAL, claims INTEGER, beneficiaries INTEGER,
        PRIMARY KEY(drug_id,year));""")
        dim[['drug_id', 'brand_name', 'generic_name']].to_sql('drugs', con, if_exists='append', index=False)
        fact[['drug_id', 'year', 'spending_usd', 'claims', 'beneficiaries']].to_sql('drug_year', con, if_exists='append', index=False)
        annual = pd.read_sql_query("""SELECT year, COUNT(*) AS reported_drugs,
        SUM(claims) AS claims, SUM(spending_usd) AS gross_spending_usd,
        SUM(spending_usd)/NULLIF(SUM(claims),0) AS spending_per_claim
        FROM drug_year GROUP BY year ORDER BY year""", con)
    annual.to_csv(output_dir / 'annual_totals.csv', index=False)
    a.to_csv(output_dir / 'drug_trends.csv', index=False)
    current.to_csv(output_dir / 'segments_2024.csv', index=False)
    (output_dir / 'run_environment.json').write_text(json.dumps({
        'python': platform.python_version(), 'pandas': pd.__version__, 'numpy': np.__version__,
        'sqlite': sqlite3.sqlite_version}, indent=2))
    print(f'Drugs: {len(dim)}; drug-years: {len(fact)}; missing beneficiaries: {fact.beneficiaries.isna().sum()}')
    print(annual.to_string(index=False))
    print(f'Eligible: {eligible.sum()}; median spending per claim: {median:.2f}')
    print(current.segment.value_counts().to_string())
    return a, current


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-dir', type=Path, default=Path('data'))
    parser.add_argument('--output-dir', type=Path, default=Path('outputs'))
    args = parser.parse_args()
    analyze(args.data_dir, args.output_dir)
