-- Top warehouses by compute credits in the window.
SELECT
    warehouse_name,
    ROUND(SUM(credits_used_compute), 1) AS credits
FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
WHERE start_time >= '{{start}}'
  AND start_time <  '{{end}}'
  AND warehouse_name IS NOT NULL
GROUP BY 1
ORDER BY 2 DESC
LIMIT {{top_n}};
