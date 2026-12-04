-- Compute credits per month per warehouse, for the selected warehouses.
SELECT
    DATE_TRUNC('month', start_time)::DATE AS month,
    warehouse_name,
    ROUND(SUM(credits_used_compute), 1)   AS credits
FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
WHERE start_time >= '{{start}}'
  AND start_time <  '{{end}}'
  AND warehouse_name IN ({{warehouses}})
GROUP BY 1, 2
ORDER BY 1, 2;
