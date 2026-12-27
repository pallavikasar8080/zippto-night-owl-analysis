-- Zippto Night Owl SQL templates (PostgreSQL syntax)
-- NOTE: Load orders.csv into orders_raw. These queries cover orders-only metrics.
-- Cost and experiment queries require the missing cost-sheet and assignment/customer tables.

-- 1. Deduplicate order/status pairs.
CREATE VIEW orders_dedup AS
SELECT *
FROM (
  SELECT o.*,
         ROW_NUMBER() OVER (
           PARTITION BY order_id, status
           ORDER BY created_at
         ) AS rn
  FROM orders_raw o
) x
WHERE rn = 1;

-- 2. Canonicalize city labels.
CREATE VIEW orders_city_clean AS
SELECT *,
  CASE
    WHEN LOWER(TRIM(city)) IN ('bengaluru','bangalore','blr') THEN 'Bengaluru'
    WHEN LOWER(TRIM(city)) IN ('mumbai','bombay') THEN 'Mumbai'
    WHEN LOWER(TRIM(city)) IN ('gurugram','gurgaon') THEN 'Gurugram'
    WHEN LOWER(TRIM(city)) IN ('hyderabad','hyd') THEN 'Hyderabad'
    ELSE NULL
  END AS city_clean
FROM orders_dedup;

-- 3. Timestamp handling must be source-aware:
-- legacy_pos timestamps ending in Z are UTC; convert to Asia/Kolkata.
-- app timestamps are local IST. Apply the equivalent timezone conversion
-- in your database after parsing the raw timestamp string.

-- 4. Delivered, non-test orders since launch.
-- Replace created_at_ist with the timezone-normalized timestamp column.
CREATE VIEW delivered_since_launch AS
SELECT *
FROM orders_city_clean
WHERE UPPER(TRIM(status)) = 'DELIVERED'
  AND LOWER(CAST(is_test AS TEXT)) NOT IN ('true','1','yes')
  AND created_at_ist >= TIMESTAMPTZ '2026-09-28 00:00:00+05:30';

-- 5. Net GMV by city. Refund rows must first be normalized by stripping -R
-- from refund order IDs and aggregated to the base order ID.
SELECT city_clean,
       SUM(gmv + COALESCE(refund_gmv,0)) AS net_gmv
FROM delivered_since_launch
GROUP BY city_clean
ORDER BY net_gmv DESC;

-- 6. Night share, AOV and on-time rate.
SELECT
  CASE WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
       THEN 'Night (00-04)' ELSE 'Day (04-24)' END AS hour_band,
  COUNT(*) AS delivered_orders,
  AVG(gmv) AS average_order_value,
  100.0 * AVG(CASE WHEN delivered_minutes <= promised_minutes THEN 1.0 ELSE 0.0 END) AS on_time_pct
FROM delivered_since_launch
GROUP BY 1;

-- 7. Refund rate by band (refund_gmv should be negative).
SELECT
  CASE WHEN EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
       THEN 'Night (00-04)' ELSE 'Day (04-24)' END AS hour_band,
  100.0 * SUM(ABS(COALESCE(refund_gmv,0))) / NULLIF(SUM(gmv),0) AS refund_rate_pct
FROM delivered_since_launch
GROUP BY 1;

-- 8. Customer night repeat rate.
SELECT 100.0 * AVG(CASE WHEN night_orders >= 2 THEN 1.0 ELSE 0.0 END) AS repeat_rate_pct
FROM (
  SELECT customer_id, COUNT(*) AS night_orders
  FROM delivered_since_launch
  WHERE EXTRACT(HOUR FROM created_at_ist) BETWEEN 0 AND 3
  GROUP BY customer_id
) c;

-- Not executable until supporting data is provided:
-- Contribution margin: net revenue after discount - rider cost - packaging
--                        - allocated night store costs (include zero-order store-nights).
-- Experiment: assigned-user level outcome from experiment_assignment LEFT JOIN user-level
--             night-order counts; do not use order totals as a substitute for user-level data.
