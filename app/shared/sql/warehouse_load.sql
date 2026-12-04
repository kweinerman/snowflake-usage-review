-- Statements per hour of day (Eastern) and share that waited more than 1 second for warehouse capacity.
SELECT
    warehouse_name,
    HOUR(CONVERT_TIMEZONE('UTC', 'America/New_York', start_time)) AS hr,
    COUNT(*)                                                      AS statements,
    ROUND(100 * AVG(IFF(queued_overload_time > 1000, 1, 0)), 1)   AS pct_queued_over_1s
FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
WHERE start_time >= '{{start}}'
  AND start_time <  '{{end}}'
  AND warehouse_name IN ({{warehouses}})
GROUP BY 1, 2
ORDER BY 1, 2;
