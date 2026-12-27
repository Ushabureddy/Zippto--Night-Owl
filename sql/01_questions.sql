-- 01_questions.sql : one query per business question. Run after 00_clean.sql. "-- Qn" lines delimit queries.
-- Q1
SELECT count(*) AS delivered_orders_after_cleaning FROM orders_clean;
-- Q2
SELECT rank() OVER (ORDER BY sum(gmv-refund_amt) DESC) AS rnk, city, round(sum(gmv-refund_amt),2) AS net_gmv
FROM orders_clean WHERE post_launch GROUP BY city ORDER BY rnk;
-- Q3
SELECT round(100.0*avg(is_night::INT),2) AS night_order_share_pct, count(*) AS orders_since_launch FROM orders_clean WHERE post_launch;
-- Q4
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS band, round(avg(gmv),2) AS aov FROM orders_clean WHERE post_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q5
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS band, round(100.0*avg(on_time::INT),2) AS on_time_pct FROM orders_clean WHERE post_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q6
WITH b AS (SELECT is_night, count(*) n, sum(cm_before_store) cm FROM order_econ WHERE post_launch GROUP BY 1),
     sc AS (SELECT sum(store_cost) sc FROM night_store_cost)
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS band, n AS orders,
       round((cm - CASE WHEN is_night THEN sc ELSE 0 END)/n,2) AS cm_per_order,
       round(cm/n,2) AS cm_per_order_before_store_cost
FROM b, sc ORDER BY 1 DESC;
-- Q7
WITH n AS (SELECT city, count(*) n, sum(cm_before_store) cm FROM order_econ WHERE post_launch AND is_night GROUP BY 1)
SELECT n.city, round((cm - store_cost)/n,2) AS night_cm_per_order, n AS night_orders, store_cost
FROM n JOIN night_store_cost USING (city) ORDER BY 2;
-- Q8
SELECT round(100.0*avg((c>=2)::INT),2) AS night_repeat_rate_pct, count(*) AS night_customers
FROM (SELECT customer_id, count(*) c FROM orders_clean WHERE post_launch AND is_night GROUP BY 1);
-- Q9
SELECT CASE WHEN is_night THEN 'night' ELSE 'day' END AS band, round(100.0*sum(refund_amt)/sum(gmv),3) AS refund_rate_pct
FROM orders_clean WHERE post_launch GROUP BY 1 ORDER BY 1 DESC;
-- Q10
SELECT (SELECT count(*) FROM raw) - (SELECT count(*) FROM dedup) AS duplicate_rows_removed_all_rows,
       (SELECT count(*) FROM raw WHERE order_id NOT LIKE '%-R') - (SELECT count(*) FROM dedup WHERE order_id NOT LIKE '%-R') AS duplicate_rows_orders_only;
-- Q11
SELECT count(*) AS raw_rows_utc FROM raw WHERE source_system='legacy_pos' AND created_at LIKE '%Z';
-- Q12 is computed in analysis/experiment.py (needs per-assigned-user denominators and CIs)
