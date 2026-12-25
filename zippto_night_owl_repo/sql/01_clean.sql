-- Raw load
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/orders.csv', header=true, all_varchar=true);
-- Normalise city and timezone BEFORE de-duplicating (copies differ in both)
CREATE OR REPLACE TABLE normalised AS
SELECT order_id, customer_id, store_id, rider_id,
  CASE lower(trim(city)) WHEN 'bombay' THEN 'Mumbai' WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
    WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
    WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city,
  CASE WHEN created_at LIKE '%Z'
    THEN strptime(created_at,'%Y-%m-%dT%H:%M:%SZ') + INTERVAL 330 MINUTE
    ELSE strptime(created_at,'%Y-%m-%d %H:%M:%S') END AS ist,
  status, gmv::DOUBLE gmv, discount::DOUBLE discount, delivery_fee::DOUBLE delivery_fee,
  coalesce(promo_code,'') promo_code, promised_minutes::INT promised_minutes,
  TRY_CAST(delivered_minutes AS DOUBLE) delivered_minutes, lower(is_test)='true' is_test
FROM raw;
CREATE OR REPLACE TABLE dedup AS SELECT DISTINCT * FROM normalised;
-- Refund rows (id suffix -R) linked back to the original order
CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id,'-R$','') order_id, -sum(gmv) refund
FROM dedup WHERE status='REFUNDED' AND NOT is_test GROUP BY 1;
-- One row per delivered, real order, with unit economics
CREATE OR REPLACE TABLE orders AS
WITH base AS (
 SELECT d.*, coalesce(r.refund,0) refund, hour(d.ist) hr, hour(d.ist)<4 AS night,
   d.ist >= TIMESTAMP '2026-09-28' AS since_launch,
   date_diff('day', DATE '2026-08-03', d.ist::DATE)//7+1 AS week, d.ist::DATE AS day,
   e.experiment_group grp, s.night_enabled
 FROM dedup d LEFT JOIN refunds r USING(order_id)
 JOIN 'data/stores.csv' s USING(store_id)
 JOIN 'data/experiment_assignment.csv' e USING(customer_id)
 WHERE d.status='DELIVERED' AND NOT d.is_test),
costed AS (
 SELECT b.*, 0.22*(gmv-discount)+delivery_fee AS net_revenue, c.rider_cost_per_order AS rider_cost, 7.0 AS packaging,
   CASE WHEN night AND since_launch THEN 2300.0/count(*) OVER (PARTITION BY store_id, day, night) ELSE 0 END AS store_cost
 FROM base b JOIN 'data/cost_rider_by_hour.csv' c ON c.hour=b.hr)
SELECT *, net_revenue-rider_cost-packaging-store_cost AS cm,
  CASE WHEN hr<4 THEN '00-04 Night' WHEN hr<6 THEN '04-06 Early' WHEN hr<12 THEN '06-12 Morning'
       WHEN hr<17 THEN '12-17 Afternoon' WHEN hr<22 THEN '17-22 Evening' ELSE '22-24 Late' END AS band
FROM costed;
-- Store-nights with no orders still cost money
CREATE OR REPLACE TABLE empty_nights AS
SELECT s.store_id, s.city, n.day::DATE AS day, 2300.0 AS cost
FROM 'data/stores.csv' s,
 (SELECT unnest(generate_series(DATE '2026-09-28', DATE '2026-11-22', INTERVAL 1 DAY)) AS day) n
WHERE s.night_enabled AND NOT EXISTS
 (SELECT 1 FROM orders o WHERE o.store_id=s.store_id AND o.day=n.day::DATE AND o.night);
