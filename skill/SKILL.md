---
name: credit-usage-review
description: Build a Snowflake usage review (warehouse compute, heatmap and queueing, top workloads, services) as a self-contained HTML report from the account's SNOWFLAKE.ACCOUNT_USAGE views. Use when the user asks for a usage review, warehouse breakdown, top query patterns, or a cost report for their own account.
---

# Credit usage review

Builds one HTML report from the shared SQL templates in `app/shared/sql/`. Read-only: only SELECT statements run.

## Inputs to confirm with the user

1. **Window:** 30, 90 or 365 days ending now (default 30).
2. **Top N warehouses:** default 7.
3. **Output path:** default `./usage_report.html` in the working directory.

## Steps

1. Get the window bounds in UTC as `YYYY-MM-DD HH:MM:SS` strings. `start` = end minus the window, `end` = now, rounded down to the hour.

2. Run the top-warehouse template first. Render it and run it with `sql_execute`:
   ```
   python app/shared/sqltemplates.py top_warehouses --start "<start>" --end "<end>" --top-n <N>
   ```
   Save the rows as `usage_data/top_warehouses.json`, a JSON array of objects with lowercase keys. Take the `warehouse_name` values as the warehouse list.

3. For each of the other templates, render with the warehouse list and run with `sql_execute`. Save each result as `usage_data/<template>.json`:
   - `monthly_by_warehouse`
   - `warehouse_heatmap`
   - `warehouse_load`
   - `workload_patterns`
   - `services_monthly` (takes no warehouse list)

   Example:
   ```
   python app/shared/sqltemplates.py monthly_by_warehouse --start "<start>" --end "<end>" --warehouses COMPUTE_WH TEAM_WH
   ```

   Run the statements exactly as rendered. Do not add, remove or rewrite SQL.

4. Build the report:
   ```
   python skill/scripts/build_report.py --data usage_data --out <output path> --title "<customer name> usage review"
   ```

5. Open the HTML file for the user and list the facts section.

## Review before sharing

- The **facts** section is computed from the data. It is safe to share after a check.
- Any explanation of *why* usage changed is interpretation. Mark it for review, or leave it out.
- Query text is not included in the report. If the user asks for SQL text, rerun `workload_patterns` with `query_text` added, and flag that the output contains SQL.
- Attributed credits exclude idle time. Say so whenever totals are quoted.

## Limits

- Column names follow the `SNOWFLAKE.ACCOUNT_USAGE` documentation. If a template fails with "invalid identifier", report the column name and stop rather than guessing a replacement.
- `ACCOUNT_USAGE` lags up to about 3 hours. The most recent hours may be incomplete.
- Stored procedure and dbt credits sit on child statements, so use execution-based figures for those.
