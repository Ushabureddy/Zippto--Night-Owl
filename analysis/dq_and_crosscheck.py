"""M1 data-quality log with counts, and an independent pandas cross-check of the headline answers."""
import duckdb, pandas as pd, numpy as np, json
c = duckdb.connect('zippto.duckdb'); q=lambda s:c.execute(s).fetchone()[0]
rows=[]
add=lambda issue,n,fix,before,after:rows.append(dict(issue=issue,rows_affected=n,fix=fix,rows_before=before,rows_after=after))
raw=q("select count(*) from raw")
add("Duplicate order_ids (same order twice, some copies via both systems with different timestamp format/city spelling)",
    raw-q("select count(*) from dedup"),"Normalise timestamp+city first, then keep 1 row per order_id",raw,q("select count(*) from dedup"))
add("UTC timestamps (legacy_pos rows end in 'Z'; app rows are IST)",q("select count(*) from raw where created_at like '%Z'"),"Add 5h30m to legacy_pos rows. Matters for the 00:00-04:00 window.",None,None)
add("...of which would be mis-bucketed if left as-is (night in IST but not in UTC, or the reverse)",
    q("select count(*) from stg where source_system='legacy_pos' and ((hour(ts_ist)<4) != (hour(replace(replace(created_at,'T',' '),'Z','')::timestamp)<4))"),"Resolved by the IST conversion",None,None)
add("City spellings (13 variants -> 4 cities)",q("select count(*) from raw where city not in ('Bengaluru','Mumbai','Gurugram','Hyderabad')"),"Map BLR/Bangalore/bengaluru, Bombay/mumbai, Gurgaon/gurugram, Hyd/hyderabad to canonical names",None,None)
add("Test orders (is_test=True, customer C_TEST_QA, gmv Rs 1)",q("select count(*) from dedup where is_test='True'"),"Drop",None,None)
add("Refunds stored as separate negative rows (-R suffix, status REFUNDED, later timestamp, mostly partial)",q("select count(*) from dedup where status='REFUNDED'"),"Linked to parent order_id; attributed to the parent's time/night flag; not counted as orders",None,None)
add("Cancelled orders (no delivery time)",q("select count(*) from dedup where status='CANCELLED' and is_test='False'"),"Excluded from delivered-order analysis",None,None)
add("Delivered, non-test, de-duplicated parent orders = analysis base",q("select count(*) from orders_clean"),"-",None,q("select count(*) from orders_clean"))
pd.DataFrame(rows).to_csv('out/data_quality_log.csv',index=False); print(pd.DataFrame(rows).to_string(index=False))
# ---- independent pandas cross-check (no SQL, different code path)
r=pd.read_csv('data/orders.csv',dtype=str)
r['ts']=pd.to_datetime(r.created_at.str.replace('T',' ').str.replace('Z',''))
r.loc[r.source_system=='legacy_pos','ts']+=pd.Timedelta(minutes=330)
r=r.drop_duplicates('order_id'); p=r[(r.status=='DELIVERED')&(r.is_test=='False')&~r.order_id.str.endswith('-R')].copy()
for col in ['gmv','discount','delivery_fee','delivered_minutes','promised_minutes']: p[col]=p[col].astype(float)
p['night']=p.ts.dt.hour<4; s=p[p.ts>='2026-09-28']
rc=pd.read_csv('data/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
s=s.assign(cm=0.22*(s.gmv-s.discount)+s.delivery_fee-s.ts.dt.hour.map(rc)-7)
n=s[s.night]; nm=(n.cm.sum()-16*56*2300)/len(n)
print('crosscheck Q1',len(p),'Q3',round(100*s.night.mean(),2),'Q6 night',round(nm,2),'day',round(s[~s.night].cm.mean(),2),'Q5',round(100*(n.delivered_minutes<=n.promised_minutes).mean(),2))
