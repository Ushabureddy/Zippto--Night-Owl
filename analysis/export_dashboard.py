import duckdb
c=duckdb.connect('zippto.duckdb')
c.execute("""COPY (
 SELECT o.order_id, o.customer_id, o.city, o.store_id, o.ts_ist, o.week_start, o.hr, o.is_night, o.post_launch,
  CASE WHEN hr<4 THEN '00-04 night' WHEN hr<10 THEN '04-10 morning' WHEN hr<16 THEN '10-16 midday' WHEN hr<22 THEN '16-22 evening' ELSE '22-24 late' END hour_band,
  coalesce(e.g,'not assigned') exp_group, o.gmv, o.discount, o.delivery_fee, o.refund_amt, o.net_revenue, o.rider_cost, o.packaging, o.cm_before_store,
  -- fixed night store cost spread evenly over that city's night orders since launch (as per cost_sheet note)
  o.cm_before_store - CASE WHEN o.is_night AND o.post_launch THEN sc.store_cost / cn.n ELSE 0 END AS cm,
  o.on_time::INT on_time
 FROM order_econ o
 LEFT JOIN (SELECT customer_id, experiment_group g FROM read_csv('data/experiment_assignment.csv', all_varchar=true)) e USING(customer_id)
 LEFT JOIN night_store_cost sc ON sc.city=o.city
 LEFT JOIN (SELECT city, count(*) n FROM order_econ WHERE is_night AND post_launch GROUP BY 1) cn ON cn.city=o.city
) TO 'dashboard/orders.parquet'""")
