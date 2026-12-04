-- Attributed compute credits by workload and month.
-- Workload = stored procedure name, dbt run, COPY INTO, or query pattern hash.
-- Attributed credits exclude idle warehouse time, so totals are below the metered bill.
WITH q AS (
    SELECT
        query_id,
        warehouse_name,
        query_parameterized_hash AS pattern_hash,
        query_text,
        DATE_TRUNC('month', start_time)::DATE AS month
    FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_HISTORY
    WHERE start_time >= '{{start}}'
      AND start_time <  '{{end}}'
      AND warehouse_name IN ({{warehouses}})
),
a AS (
    SELECT query_id, credits_attributed_compute AS credits
    FROM SNOWFLAKE.ACCOUNT_USAGE.QUERY_ATTRIBUTION_HISTORY
    WHERE start_time >= '{{start}}'
      AND start_time <  '{{end}}'
      AND warehouse_name IN ({{warehouses}})
),
classified AS (
    SELECT
        q.warehouse_name,
        q.month,
        a.credits,
        CASE
            WHEN q.query_text ILIKE 'CALL %'
                THEN 'CALL ' || UPPER(REGEXP_SUBSTR(q.query_text, '^\\s*CALL\\s+([A-Za-z0-9_."$]+)', 1, 1, 'ie', 1))
            WHEN q.query_text ILIKE '%EXECUTE DBT PROJECT%'
                THEN 'dbt project run'
            WHEN q.query_text ILIKE 'COPY INTO%'
                THEN 'COPY INTO (export or load)'
            ELSE 'query pattern ' || LEFT(q.pattern_hash, 8)
        END AS workload
    FROM q
    JOIN a ON a.query_id = q.query_id
)
SELECT
    workload,
    warehouse_name,
    month,
    ROUND(SUM(credits), 1) AS credits,
    COUNT(*)               AS statements
FROM classified
GROUP BY 1, 2, 3
ORDER BY credits DESC
LIMIT 500;
