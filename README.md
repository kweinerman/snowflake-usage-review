# Snowflake usage review: Streamlit app and Cortex Code skill

A read-only Snowflake usage review for your account. It shows where compute credits go, when warehouses are busy and waiting, and which recurring workloads drive usage. Two front ends share the same SQL:

- **Streamlit in Snowflake app** (`app/`): live, interactive, runs inside your account.
- **Cortex Code skill** (`skill/`): ask Cortex Code for a usage review; it runs the same SQL and writes a self-contained HTML file.

## Status

**Not yet tested against a live account.** The SQL, app and report builder were written against the `SNOWFLAKE.ACCOUNT_USAGE` documentation and were not run in a Snowflake account before this release. Expect possible column-name or grant issues on first run. If a query fails, the error names the object or column; please report it.

The safety-net section includes budget and resource monitor SQL that has not been checked against your account's current syntax. Confirm it against the linked Snowflake docs before running it.

## What you need

Your admin must grant the app's role the following. Replace the placeholders in `setup/01_privileges.sql` first.

```sql
GRANT IMPORTED PRIVILEGES ON DATABASE SNOWFLAKE TO ROLE <app_role>;
GRANT USAGE ON WAREHOUSE <wh> TO ROLE <app_role>;
GRANT USAGE ON SCHEMA <db>.<schema> TO ROLE <app_role>;
GRANT CREATE STREAMLIT ON SCHEMA <db>.<schema> TO ROLE <app_role>;
GRANT CREATE STAGE ON SCHEMA <db>.<schema> TO ROLE <app_role>;
```

The app is read-only. It runs SELECT statements against usage history and changes nothing in your account. It needs no write access to any table.

## Install the Streamlit app

1. Run `setup/01_privileges.sql` as ACCOUNTADMIN, with the placeholders filled in.
2. Run `setup/02_deploy_app.sql` as the app role. It creates a stage, uploads `app/`, and creates the Streamlit app. Or deploy with the Snowflake CLI: `snow streamlit deploy --replace`.
3. Open the app in Snowsight. Grant `USAGE` on the app to any role that should see it.

## Use the Cortex Code skill

Open this repo in Cortex Code and ask for a usage review. The skill asks for the window, the number of warehouses, and an output path. It runs the same SQL and writes one HTML file that opens offline.

Review the file before sharing. The facts section is computed from your data. Any explanation of why usage changed is an interpretation to check with the owning team.

## Repo layout

```
app/
  streamlit_app.py        Streamlit app: Overview, Warehouses, Workloads, Safety net
  environment.yml
  shared/
    sqltemplates.py       renders the SQL templates (used by app and skill)
    sql/                  shared SQL: top_warehouses, monthly_by_warehouse, warehouse_heatmap,
                          warehouse_load, workload_patterns, services_monthly
skill/
  SKILL.md                Cortex Code workflow and review guardrails
  scripts/build_report.py builds the HTML report from query results
  assets/chart.umd.js     Chart.js, embedded so the report works offline
setup/
  01_privileges.sql       grants
  02_deploy_app.sql       stage, upload and CREATE STREAMLIT
```

## Limits

- Usage history lags up to about 3 hours and keeps about a year of data.
- Attributed credits exclude idle warehouse time, so they sum to less than the metered bill.
- Stored procedure and dbt credits sit on child statements. Use execution time for those.
- Credits only. Dollar figures need your contract rate or `ORGANIZATION_USAGE` access.
- Query text in the app is not shown in full.
