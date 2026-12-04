-- Serverless and other non-warehouse compute credits per month and service type.
SELECT
    DATE_TRUNC('month', usage_date)::DATE AS month,
    service_type,
    ROUND(SUM(credits_used_compute), 1)   AS credits
FROM SNOWFLAKE.ACCOUNT_USAGE.METERING_DAILY_HISTORY
WHERE usage_date >= '{{start}}'
  AND usage_date <  '{{end}}'
  AND service_type <> 'WAREHOUSE_METERING'
GROUP BY 1, 2
HAVING SUM(credits_used_compute) > 0
ORDER BY 1, 2;
