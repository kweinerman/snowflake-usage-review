-- Credits by weekday and hour (Eastern time) per warehouse.
-- days = number of distinct dates behind each cell, so avg = credits / days.
SELECT
    warehouse_name,
    DAYOFWEEKISO(CONVERT_TIMEZONE('UTC', 'America/New_York', start_time)) AS dow,
    HOUR(CONVERT_TIMEZONE('UTC', 'America/New_York', start_time))         AS hr,
    ROUND(SUM(credits_used_compute), 2)                                   AS credits,
    COUNT(DISTINCT DATE(CONVERT_TIMEZONE('UTC', 'America/New_York', start_time))) AS days
FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
WHERE start_time >= '{{start}}'
  AND start_time <  '{{end}}'
  AND warehouse_name IN ({{warehouses}})
GROUP BY 1, 2, 3
ORDER BY 1, 2, 3;
