# One ARR definition: a small dbt demo

**All data is synthetic.** Not real company data.

Problem: Sales and Finance report different "ARR" for the same month. This project explains the gap
and replaces it with one tested definition.

## Run it (Windows)

    py -m venv .venv
    .venv\Scripts\pip install dbt-duckdb
    .venv\Scripts\python scripts\make_data.py
    .venv\Scripts\dbt build --profiles-dir .

Then open `report.html`. A written walkthrough is in `arr_walkthrough.html`.

## Flow

    seeds (contract lines, product types)
      -> stg_contract_lines        clean and type
      -> int_contract_lines        annualise, flag recurring
      -> fct_arr_monthly           governed ARR, account x month
           -> fct_arr_bridge       new / expansion / contraction / churn
      -> rpt_arr_reconciliation    Sales view -> Finance view -> governed ARR

## Assumptions to confirm with Finance
- Credits are consumption, not recurring.
- Contracts start on the 1st and end on a month end.
- Single currency, no ramped pricing.
- "New" includes any account returning from zero ARR.

Built on DuckDB so it runs on a laptop. It has not been run on Snowflake.
