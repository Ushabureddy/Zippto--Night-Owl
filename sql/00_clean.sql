-- 00_clean.sql : raw -> cleaned, delivered, de-duplicated orders (DuckDB)
-- Timestamps: legacy_pos rows are stamped in UTC (trailing 'Z'); app rows are IST. Convert BEFORE anything else,
-- because a UTC 18:30-22:30 order is actually 00:00-04:00 IST (inside the night window).
CREATE OR REPLACE TABLE raw AS SELECT * FROM read_csv('data/orders.csv', all_varchar=true);

CREATE OR REPLACE TABLE stg AS
SELECT *,
  CASE WHEN source_system='legacy_pos'
       THEN replace(replace(created_at,'T',' '),'Z','')::TIMESTAMP + INTERVAL 330 MINUTE
       ELSE created_at::TIMESTAMP END                                    AS ts_ist,
  CASE lower(trim(city))
       WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru'
       WHEN 'mumbai' THEN 'Mumbai'       WHEN 'bombay' THEN 'Mumbai'
       WHEN 'gurugram' THEN 'Gurugram'   WHEN 'gurgaon' THEN 'Gurugram'
       WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad' END AS city_clean
FROM raw;

-- Duplicates: same order_id appearing more than once (identical after fixing timestamp + city; some copies
-- came via both systems, so they only look different in raw form). Keep one row per order_id.
CREATE OR REPLACE TABLE dedup AS
SELECT * EXCLUDE (rn) FROM (
  SELECT *, row_number() OVER (PARTITION BY order_id ORDER BY (source_system='app') DESC, created_at) rn FROM stg)
WHERE rn=1;

-- Delivered, non-test parent orders (refund rows end in '-R' and are negative; cancelled have no delivery)
CREATE OR REPLACE TABLE orders_clean AS
SELECT d.order_id, d.customer_id, d.store_id, d.rider_id, d.city_clean AS city, d.ts_ist,
       d.ts_ist::DATE AS order_date, hour(d.ts_ist) AS hr,
       date_trunc('week', d.ts_ist)::DATE AS week_start,
       (hour(d.ts_ist) < 4) AS is_night,
       (d.ts_ist >= TIMESTAMP '2026-09-28 00:00:00') AS post_launch,
       d.gmv::DOUBLE AS gmv, d.discount::DOUBLE AS discount, d.delivery_fee::DOUBLE AS delivery_fee,
       d.promo_code, d.promised_minutes::INT AS promised_minutes, d.delivered_minutes::DOUBLE AS delivered_minutes,
       (d.delivered_minutes::DOUBLE <= d.promised_minutes::DOUBLE) AS on_time,
       coalesce(r.refund_amt,0) AS refund_amt,
       d.source_system
FROM dedup d
LEFT JOIN (SELECT replace(order_id,'-R','') AS oid, -gmv::DOUBLE AS refund_amt FROM dedup WHERE status='REFUNDED') r
       ON r.oid = d.order_id
WHERE d.status='DELIVERED' AND d.is_test='False' AND d.order_id NOT LIKE '%-R';
-- NOTE: a refund row carries its own later timestamp, so refunds are attributed to the PARENT order's time/night flag.

CREATE OR REPLACE TABLE rider_cost AS SELECT hour::INT hr, rider_cost_per_order::DOUBLE rider_cost FROM read_csv('data/cost_rider_by_hour.csv', all_varchar=true);
CREATE OR REPLACE TABLE stores AS SELECT store_id, city, night_enabled::BOOLEAN night_enabled FROM read_csv('data/stores.csv', all_varchar=true);

-- order-level unit economics (cost_sheet.json: net revenue = 22% x (GMV - discount) + delivery fee; packaging Rs 7)
CREATE OR REPLACE TABLE order_econ AS
SELECT o.*, rc.rider_cost, 7.0 AS packaging,
       0.22*(o.gmv-o.discount)+o.delivery_fee AS net_revenue,
       0.22*(o.gmv-o.discount)+o.delivery_fee - rc.rider_cost - 7.0 AS cm_before_store
FROM orders_clean o JOIN rider_cost rc USING (hr);

-- night store cost: Rs 2,300 per night-enabled store per night (28 Sep .. 22 Nov = 56 nights), incl. store-nights with no orders
CREATE OR REPLACE TABLE night_store_cost AS
SELECT s.city, count(*) AS n_stores, 56 AS n_nights, count(*)*56*2300.0 AS store_cost
FROM stores s WHERE s.night_enabled GROUP BY 1;
