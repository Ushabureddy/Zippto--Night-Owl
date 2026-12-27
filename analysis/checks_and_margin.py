"""Randomisation follow-up (signup imbalance) + M2 margin by hour band and city + dashboard export."""
import duckdb, numpy as np, pandas as pd, statsmodels.formula.api as smf
c = duckdb.connect('zippto.duckdb')
u = c.execute("""
WITH n AS (SELECT customer_id, count(*) n_night FROM order_econ WHERE post_launch AND is_night GROUP BY 1),
     p AS (SELECT customer_id, count(*) n_pre FROM order_econ WHERE NOT post_launch GROUP BY 1)
SELECT e.customer_id, e.g, cu.city, cu.signup, coalesce(n_night,0) n_night, coalesce(n_pre,0) n_pre
FROM (SELECT customer_id, experiment_group g FROM read_csv('data/experiment_assignment.csv', all_varchar=true)) e
JOIN (SELECT customer_id, city, signup_date::DATE signup FROM read_csv('data/customers.csv', all_varchar=true)) cu USING(customer_id)
LEFT JOIN n USING(customer_id) LEFT JOIN p USING(customer_id)""").fetchdf()
u['free']=(u.g=='free_delivery').astype(int); u['signup_day']=(u.signup-pd.Timestamp('2026-01-01')).dt.days
print(u.groupby('g').signup_day.describe()[['mean','std','min','max']])
print(u.groupby('g').signup.apply(lambda s:(s>pd.Timestamp('2026-08-03')).mean()).rename('share_signed_up_after_3Aug'))
m0 = smf.ols('n_night ~ free', u).fit(cov_type='HC1'); m1 = smf.ols('n_night ~ free + signup_day + n_pre + C(city)', u).fit(cov_type='HC1')
print('unadjusted', m0.params['free'], m0.conf_int().loc['free'].tolist()); print('adjusted  ', m1.params['free'], m1.conf_int().loc['free'].tolist(), m1.pvalues['free'])
# M2: margin by hour band x city, since launch
c.execute("""CREATE OR REPLACE TABLE band_city AS
WITH b AS (SELECT CASE WHEN hr<4 THEN '00-04 night' WHEN hr<10 THEN '04-10 morning' WHEN hr<16 THEN '10-16 midday' WHEN hr<22 THEN '16-22 evening' ELSE '22-24 late' END band,
 city, is_night, count(*) n, sum(gmv) gmv, sum(net_revenue) rev, sum(rider_cost) rider, sum(packaging) pack, sum(cm_before_store) cm FROM order_econ WHERE post_launch GROUP BY 1,2,3)
SELECT b.band, b.city, n orders, round(gmv/n,1) aov, round(rev/n,2) net_rev_per_order, round(rider/n,2) rider_per_order, round(pack/n,2) pack_per_order,
 round(cm/n,2) cm_before_store, round(CASE WHEN is_night THEN (cm-sc.store_cost)/n ELSE cm/n END,2) cm_per_order
FROM b LEFT JOIN night_store_cost sc ON sc.city=b.city AND b.is_night ORDER BY 1,2""")
print(c.execute("select * from band_city").fetchdf().to_string(index=False))
print(c.execute("""select is_night, round(sum(gmv)/count(*),1) aov, round(sum(0.22*(gmv-discount))/count(*),2) goods_margin, round(avg(delivery_fee),2) fee,
  round(avg(net_revenue),2) net_rev, round(avg(rider_cost),2) rider, round(avg(discount),2) disc from order_econ where post_launch group by 1""").fetchdf())
# break-even night volume per store-night
print(c.execute("""select count(*)/ (16*56.0) night_orders_per_store_night, avg(cm_before_store) cm_pre_store, 2300/avg(cm_before_store) breakeven_orders_per_store_night from order_econ where post_launch and is_night""").fetchdf())
print(c.execute("""select city, count(*)/(4*56.0) per_store_night, avg(cm_before_store) cm, 2300/avg(cm_before_store) breakeven from order_econ where post_launch and is_night group by 1""").fetchdf())
# refund-adjusted sensitivity
print(c.execute("""select is_night, round((sum(cm_before_store)-sum(refund_amt))/count(*),2) cm_if_refund_fully_lost_before_store from order_econ where post_launch group by 1""").fetchdf())
# discount mix at night (NIGHT15) ; free-delivery effect with fee
print(c.execute("""select is_night, round(avg((promo_code is not null)::int)*100,1) promo_pct, round(avg(discount),2) avg_disc from order_econ where post_launch group by 1""").fetchdf())
c.execute("COPY (SELECT * FROM order_econ) TO 'out/order_econ.parquet'")
