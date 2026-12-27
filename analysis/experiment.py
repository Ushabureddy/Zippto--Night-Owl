"""M4 / Q12 experiment readout. Run after run_sql.py. python3 -I analysis/experiment.py"""
import duckdb, numpy as np, pandas as pd, json
from scipy import stats
c = duckdb.connect('zippto.duckdb')
c.execute("CREATE OR REPLACE TABLE exp AS SELECT customer_id, experiment_group g FROM read_csv('data/experiment_assignment.csv', all_varchar=true)")
c.execute("CREATE OR REPLACE TABLE cust AS SELECT customer_id, city, signup_date::DATE signup FROM read_csv('data/customers.csv', all_varchar=true)")
out = {}
u = c.execute("""
WITH n AS (SELECT customer_id, count(*) n_night, sum(gmv) night_gmv, sum(cm_before_store) night_cm
           FROM order_econ WHERE post_launch AND is_night GROUP BY 1),
     d AS (SELECT customer_id, count(*) n_day FROM order_econ WHERE post_launch AND NOT is_night GROUP BY 1),
     p AS (SELECT customer_id, count(*) n_pre FROM order_econ WHERE NOT post_launch GROUP BY 1)
SELECT e.customer_id, e.g, cu.city, cu.signup,
       coalesce(n_night,0) n_night, coalesce(night_gmv,0) night_gmv, coalesce(night_cm,0) night_cm,
       coalesce(n_day,0) n_day, coalesce(n_pre,0) n_pre
FROM exp e JOIN cust cu USING (customer_id) LEFT JOIN n USING (customer_id) LEFT JOIN d USING (customer_id) LEFT JOIN p USING (customer_id)
""").fetchdf()
f, k = u[u.g=='free_delivery'], u[u.g=='control']
# --- randomisation checks
sizes = (len(f), len(k)); out['group_sizes']=dict(free=len(f), control=len(k))
out['srm_p'] = float(stats.chisquare(list(sizes)).pvalue)
out['balance_city_chi2_p'] = float(stats.chi2_contingency(pd.crosstab(u.g,u.city))[1])
out['balance_pre_orders'] = dict(free=float(f.n_pre.mean()), control=float(k.n_pre.mean()), p=float(stats.ttest_ind(f.n_pre,k.n_pre,equal_var=False).pvalue))
sd = (u.signup - pd.Timestamp('2026-01-01')).dt.days
out['balance_signup_day_p'] = float(stats.ttest_ind(sd[u.g=='free_delivery'], sd[u.g=='control'], equal_var=False).pvalue)
# --- effect on a per-user metric: diff in means, Welch CI, and relative lift (delta-method CI)
def effect(col, name):
    a, b = f[col].values, k[col].values
    ma, mb = a.mean(), b.mean(); se = np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
    diff = ma-mb; t = stats.ttest_ind(a,b,equal_var=False)
    # relative lift CI via delta method
    lift = ma/mb-1; se_l = np.sqrt((a.var(ddof=1)/len(a))/mb**2 + (ma**2*b.var(ddof=1)/len(b))/mb**4)
    out[name] = dict(free=float(ma), control=float(mb), diff=float(diff), diff_ci=[float(diff-1.96*se), float(diff+1.96*se)],
                     lift_pct=float(100*lift), lift_ci_pct=[float(100*(lift-1.96*se_l)), float(100*(lift+1.96*se_l))], p=float(t.pvalue))
u['conv'] = (u.n_night>0).astype(int); f, k = u[u.g=='free_delivery'], u[u.g=='control']
for col,name in [('n_night','night_orders_per_user'),('conv','night_conversion'),('night_gmv','night_gmv_per_user'),
                 ('night_cm','night_cm_per_user_before_store_cost'),('n_day','day_orders_per_user_spillover')]:
    effect(col,name)
# conversion via 2-proportion z-test
p1,p2 = f.conv.mean(), k.conv.mean(); pp=(f.conv.sum()+k.conv.sum())/len(u)
out['conversion_ztest_p'] = float(2*(1-stats.norm.cdf(abs(p1-p2)/np.sqrt(pp*(1-pp)*(1/len(f)+1/len(k))))))
# AOV and margin per ORDER (order-level, clustered by user -> bootstrap over users)
o = c.execute("""SELECT o.customer_id, e.g, gmv, cm_before_store cm, delivery_fee FROM order_econ o JOIN exp e USING(customer_id) WHERE post_launch AND is_night""").fetchdf()
out['night_aov'] = {g: float(o[o.g==g].gmv.mean()) for g in ['free_delivery','control']}
out['night_cm_per_order_before_store'] = {g: float(o[o.g==g].cm.mean()) for g in ['free_delivery','control']}
out['night_avg_delivery_fee'] = {g: float(o[o.g==g].delivery_fee.mean()) for g in ['free_delivery','control']}
rng = np.random.default_rng(7); by = {g: o[o.g==g].groupby('customer_id')[['gmv','cm']].agg(['sum','count']) for g in ['free_delivery','control']}
def boot(g, ids):
    s = by[g].loc[ids]; return s[('gmv','sum')].sum()/s[('gmv','count')].sum(), s[('cm','sum')].sum()/s[('cm','count')].sum()
ids = {g: by[g].index.values for g in by}; B=[]
for _ in range(1000):
    a = boot('free_delivery', rng.choice(ids['free_delivery'], len(ids['free_delivery']))); b = boot('control', rng.choice(ids['control'], len(ids['control'])))
    B.append((a[0]-b[0], a[1]-b[1]))
B=np.array(B); out['aov_diff_boot_ci']=[float(np.percentile(B[:,0],2.5)),float(np.percentile(B[:,0],97.5))]
out['cm_per_order_diff_boot_ci']=[float(np.percentile(B[:,1],2.5)),float(np.percentile(B[:,1],97.5))]
# --- novelty: weekly night orders per assigned user by group, lift by week
wk = c.execute("""SELECT week_start, e.g, count(*) n FROM order_econ o JOIN exp e USING(customer_id) WHERE post_launch AND is_night GROUP BY 1,2""").fetchdf()
nu = u.g.value_counts()
wk['per_user'] = wk.apply(lambda r: r.n/nu[r.g], axis=1)
pv = wk.pivot(index='week_start', columns='g', values='per_user'); pv['lift_pct']=100*(pv.free_delivery/pv.control-1)
pv['week_no']=range(1,len(pv)+1)
out['weekly']=pv.reset_index().astype({'week_start':str}).to_dict('records')
sl = stats.linregress(pv.week_no, pv.lift_pct); out['novelty_trend_slope_pct_per_week']=float(sl.slope); out['novelty_trend_p']=float(sl.pvalue)
# --- economics of the incentive: extra orders vs revenue given up (fee waived)
out['promo_mix'] = c.execute("""SELECT e.g, coalesce(promo_code,'none') promo, count(*) n FROM order_econ o JOIN exp e USING(customer_id) WHERE post_launch AND is_night GROUP BY 1,2 ORDER BY 1,2""").fetchdf().to_dict('records')
json.dump(out, open('out/experiment.json','w'), indent=1, default=str); pv.to_csv('out/experiment_weekly.csv')
print(json.dumps(out, indent=1, default=str))
