"""Zippto Night Owl dashboard (Streamlit). Run: streamlit run dashboard/app.py"""
from pathlib import Path
import pandas as pd, plotly.graph_objects as go, streamlit as st

HERE = Path(__file__).parent
DAY, NIGHT, INK, SUB, BAD = "#257de0", "#f47230", "#14213d", "#5b6b85", "#d92d20"
st.set_page_config(page_title="Night Owl | Zippto", page_icon="🌙", layout="wide")

st.markdown("""
<style>
.stApp {background: linear-gradient(135deg,#e6f0ff 0%,#f5f9ff 50%,#e9f1ff 100%);}
header[data-testid="stHeader"] {background: transparent;}
#MainMenu, footer {visibility: hidden;}
.block-container {padding-top: 1.2rem; padding-bottom: 1.5rem; max-width: 1500px;}
section[data-testid="stSidebar"] > div {background: linear-gradient(180deg,#ffffff 0%,#eef4ff 100%);
    border-right: 1px solid #dfe8f7; box-shadow: 4px 0 24px rgba(37,125,224,.08);}
div[data-testid="stVerticalBlockBorderWrapper"]:has(> div > div[data-testid="stVerticalBlock"] .card-title) {
    background: #fff; border: 1px solid #e3ecfa; border-radius: 20px; box-shadow: 0 6px 22px rgba(37,90,170,.10);}
.card-title {font-weight: 700; font-size: 1.05rem; color: #14213d; margin: 0;}
.card-sub {font-size: .82rem; color: #5b6b85; margin: 0 0 4px 0;}
.kpi-grid {display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:12px;}
.kpi {min-width:0; background:#fff; border:1px solid #e3ecfa; border-radius:18px; padding:14px 16px; box-shadow:0 6px 22px rgba(37,90,170,.10);
      display:flex; gap:12px; align-items:center; min-height:96px;}
.kpi .bar {width:6px; align-self:stretch; border-radius:6px; flex:none;}
.kpi .ic {width:44px; height:44px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:21px; flex:none;}
.kpi .lb {font-size:.85rem; color:#5b6b85; margin:0; line-height:1.1;}
.kpi .vl {font-size:1.45rem; font-weight:800; color:#14213d; margin:0; line-height:1.15; white-space:nowrap;}
.kpi .sb {font-size:.68rem; color:#5b6b85; margin:0; white-space:normal; line-height:1.2;}
h1.title {font-size:2.1rem !important; font-weight:800; color:#14213d; margin:0; padding-top:0 !important; border-left:5px solid #257de0; padding-left:14px; line-height:1.15;}
.subtitle {color:#5b6b85; margin:4px 0 0 19px; font-size:.95rem;}
.note {font-size:.78rem; color:#5b6b85;}
</style>""", unsafe_allow_html=True)

@st.cache_data
def load():
    d = pd.read_parquet(HERE / "orders.parquet")
    d["week_start"] = pd.to_datetime(d.week_start)
    return d
@st.cache_data
def load_exp():
    p = HERE.parent / "out" / "experiment_weekly.csv"
    return pd.read_csv(p) if p.exists() else None
df = load(); exp = load_exp()

# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.image(str(HERE / "logo.png"), width=110)
    st.markdown("<h2 style='margin:0;color:#14213d'>Night Owl</h2><p class='note'>Zippto delivery analytics</p>", unsafe_allow_html=True)
    st.markdown("#### Filters")
    period = st.radio("Period", ["Since launch (28 Sep)", "All 16 weeks"], label_visibility="collapsed")
    base = df[df.post_launch] if period.startswith("Since") else df
    city = st.selectbox("City", ["All"] + sorted(base.city.unique()))
    bands = sorted(base.hour_band.unique()); band = st.selectbox("Hour band", ["All"] + bands)
    wks = sorted(base.week_start.dt.date.unique())
    w0, w1 = st.select_slider("Week", options=wks, value=(wks[0], wks[-1]), format_func=lambda x: x.strftime("%d %b"))
    grp = st.selectbox("Experiment group", ["All"] + sorted(g for g in base.exp_group.unique() if g != "not assigned"))
    st.markdown("---")
    st.markdown("<p class='note'><b>Night</b> = 00:00-04:00 IST<br><b>Since launch</b> = 28 Sep<br>Delivered, cleaned orders</p>", unsafe_allow_html=True)

f = base[base.week_start.dt.date.between(w0, w1)]
if city != "All": f = f[f.city == city]
if band != "All": f = f[f.hour_band == band]
if grp != "All": f = f[f.exp_group == grp]

# ------------------------------------------------------------------ header
st.markdown("<h1 class='title'>Are late-night orders making money?</h1>", unsafe_allow_html=True)
st.markdown(f"<p class='subtitle'>Zippto midnight-4 AM delivery &bull; {w0:%d %b} - {(pd.Timestamp(w1)+pd.Timedelta(days=6)):%d %b %Y} &bull; "
            f"night orders lose ₹21.5 each after fixed store cost (full period, all cities)</p>", unsafe_allow_html=True)
st.write("")
if f.empty:
    st.warning("No orders match these filters."); st.stop()

night, day = f[f.is_night], f[~f.is_night]
def rep(x):
    c = x.groupby("customer_id").size(); return 100 * (c >= 2).mean() if len(c) else float("nan")
def pair(a, b, fmt):
    fa = fmt(a) if len(night) else "-"; fb = fmt(b) if len(day) else "-"; return f"night {fa} | day {fb}"
net_gmv = (f.gmv - f.refund_amt).sum() / 1e6
kp = [("", "#dbeafe", "Orders", f"{len(f):,}", f"night {len(night):,} ({100*len(night)/len(f):.1f}%)"),
      ("", "#d1fae5", "GMV", f"₹{f.gmv.sum()/1e6:.1f}M", f"net of refunds ₹{net_gmv:.1f}M"),
      ("", "#ede9fe", "AOV", f"₹{f.gmv.mean():.0f}", pair(night.gmv.mean(), day.gmv.mean(), lambda v: f"₹{v:.0f}")),
      ("", "#ffe4d6", "Margin / order", f"₹{f.cm.mean():.1f}", pair(night.cm.mean(), day.cm.mean(), lambda v: f"{v:+.1f}")),
      ("", "#d9f7e3", "Repeat rate (2+)", f"{rep(f):.1f}%", f"night customers {rep(night):.1f}%" if len(night) else "night customers -"),
      ("", "#ece4fb", "On-time", f"{100*f.on_time.mean():.1f}%", pair(night.on_time.mean(), day.on_time.mean(), lambda v: f"{100*v:.1f}%"))]
cards = "".join(f"<div class='kpi'><div class='bar' style='background:{bg}'></div><div><p class='lb'>{lb}</p>"
                f"<p class='vl'>{vl}</p><p class='sb'>{sb}</p></div></div>" for ic, bg, lb, vl, sb in kp)
st.markdown(f"<div class='kpi-grid'>{cards}</div>", unsafe_allow_html=True)
st.write("")

def style(fig, h=300):
    fig.update_layout(height=h, margin=dict(l=8, r=8, t=8, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(family="Segoe UI, Arial", color=INK, size=12),
                      legend=dict(orientation="h", y=1.12, x=0, title_text=""), bargap=.35)
    fig.update_xaxes(showgrid=False, zeroline=False, linecolor="#dfe8f7"); fig.update_yaxes(gridcolor="#e8eef9", zeroline=True, zerolinecolor="#9fb0c9")
    return fig
def card(title, sub):
    box = st.container(border=True); box.markdown(f"<p class='card-title'>{title}</p><p class='card-sub'>{sub}</p>", unsafe_allow_html=True); return box
CFG = {"displayModeBar": False}
order = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]

c1, c2, c3 = st.columns([1.25, 1.05, .85])
with c1:
  with card("Margin per order by city", "Contribution margin per delivered order (₹), night vs day, after night-store cost"):
      m = f.assign(b=f.is_night.map({True: "Night", False: "Day"})).groupby(["city", "b"]).cm.mean().unstack().reindex(order).dropna(how="all")
      fig = go.Figure()
      for b, colr in [("Day", DAY), ("Night", NIGHT)]:
          if b in m: fig.add_bar(x=m.index, y=m[b].round(1), name=b, marker_color=colr, text=m[b].round(0).astype(int), textposition="outside", cliponaxis=False)
      fig.update_layout(barmode="group"); st.plotly_chart(style(fig), width="stretch", config=CFG, key="m_city")
with c2:
    with card("Weekly order volume", "Delivered orders per week, split into night and day"):
        w = f.groupby(["week_start", "is_night"]).size().unstack(fill_value=0).rename(columns={False: "Day", True: "Night"})
        fig = go.Figure()
        for b, colr in [("Day", DAY), ("Night", NIGHT)]:
            if b in w: fig.add_bar(x=w.index.strftime("%d %b"), y=w[b], name=b, marker_color=colr)
        fig.update_layout(barmode="stack"); st.plotly_chart(style(fig), width="stretch", config=CFG, key="w_orders")
with c3:
    with card("Orders by hour of day", "Delivered orders per hour (IST); orange = night window 00:00-04:00"):
        h = f.groupby("hr").size().reindex(range(24), fill_value=0)
        fig = go.Figure(go.Bar(x=h.index, y=h.values, marker_color=[NIGHT if i < 4 else DAY for i in h.index]))
        fig.update_layout(showlegend=False); st.plotly_chart(style(fig), width="stretch", config=CFG, key="h_orders")

d1, d2 = st.columns([1, 1.2])
with d1:
    with card("Free-delivery experiment", "Night orders per assigned user by week, free delivery vs control; labels show lift (not affected by filters)"):
        if exp is None: st.info("out/experiment_weekly.csv not found.")
        else:
            lab = [f"W{int(n)}<br>{l:+.0f}%" if abs(l) >= .5 else f"W{int(n)}<br>0%" for n, l in zip(exp.week_no, exp.lift_pct)]
            fig = go.Figure()
            fig.add_scatter(x=lab, y=exp.free_delivery, name="Free delivery", mode="lines+markers", line=dict(color=NIGHT, width=3), marker=dict(size=9))
            fig.add_scatter(x=lab, y=exp.control, name="Control", mode="lines+markers", line=dict(color=DAY, width=3), marker=dict(size=9))
            fig.update_yaxes(range=[.065, .115]); st.plotly_chart(style(fig, 310), width="stretch", config=CFG, key="exp")
with d2:
    with card("Drill-down: city, store, hour", "Pick a city, then a store, then an hour to see night vs day economics"):
        def summ(g):
            n, dd = g[g.is_night], g[~g.is_night]
            return pd.Series({"Night orders": len(n), "Night AOV": n.gmv.mean(), "Night margin": n.cm.mean(), "Day margin": dd.cm.mean(), "Night on-time %": 100 * n.on_time.mean()})
        cfg = {"Night AOV": st.column_config.NumberColumn(format="₹%.0f"), "Night margin": st.column_config.NumberColumn(format="₹%.1f"),
               "Day margin": st.column_config.NumberColumn(format="₹%.1f"), "Night on-time %": st.column_config.NumberColumn(format="%.0f%%"),
               "Night orders": st.column_config.NumberColumn(format="%d")}
        _n = lambda f_: (lambda v: v if isinstance(v, str) else ("–" if pd.isna(v) else f_(v)))
        def dash(t):
            t = t.copy(); c = [x for x in t.columns if x not in ("City", "Store")]; t[c] = t[c].astype(object).where(t[c].notna(), "–"); return t
        FMT = {"Night orders": _n(lambda v: f"{v:,.0f}"), "Night AOV": _n(lambda v: f"₹{v:.0f}"), "Night margin": _n(lambda v: f"₹{v:.1f}"),
               "Day margin": _n(lambda v: f"₹{v:.1f}"), "Night on-time %": _n(lambda v: f"{v:.0f}%"), "Orders": _n(lambda v: f"{v:,.0f}"),
               "AOV": _n(lambda v: f"₹{v:.0f}"), "Margin": _n(lambda v: f"₹{v:.1f}"), "On-time %": _n(lambda v: f"{v:.0f}%")}
        red = lambda v: f"color:{BAD};font-weight:700" if isinstance(v, (int, float)) and v < 0 else ""
        
        t1 = f.groupby("city").apply(summ, include_groups=False).reindex([c for c in order if c in f.city.unique()]).reset_index().rename(columns={"city": "City"})
        # selection buttons above the table: City -> Store -> Hour
        s1, s2, s3 = st.columns(3)
        pick_city = s1.selectbox("City", ["All cities"] + list(t1.City), key="dd_city")
        stores_in = sorted(f[f.city == pick_city].store_id.unique()) if pick_city != "All cities" else []
        pick_store = s2.selectbox("Store", ["All stores"] + stores_in, key="dd_store", disabled=pick_city == "All cities")
        hlab = lambda h_: "All hours" if h_ == "All hours" else f"{h_:02d}:00-{(h_+1)%24:02d}:00" + (" (night)" if h_ < 4 else "")
        pick_hour = s3.selectbox("Hour (IST)", ["All hours"] + list(range(24)), format_func=hlab, key="dd_hour")
        g = f if pick_hour == "All hours" else f[f.hr == pick_hour]
        crumb = " > ".join(["All cities" if pick_city == "All cities" else pick_city] + ([] if pick_store == "All stores" else [pick_store]) + ([] if pick_hour == "All hours" else [hlab(pick_hour)]))
        st.markdown(f"<p class='note'>Showing: <b>{crumb}</b></p>", unsafe_allow_html=True)

        def show(t, cols):
            if t.empty: st.info("No orders for this selection."); return
            st.dataframe(dash(t).style.map(red, subset=cols).format({k: v for k, v in FMT.items() if k in t.columns}), hide_index=True, width="stretch")

        if pick_store != "All stores" and pick_hour != "All hours":
            o = g[g.store_id == pick_store].sort_values("ts_ist").head(300)
            o = o.assign(Time=o.ts_ist.dt.strftime("%d %b %H:%M"), Group=o.exp_group.astype(str), OnTime=o.on_time.map({True: "yes", False: "no", 1: "yes", 0: "no"}))
            t4 = o[["order_id", "Time", "gmv", "cm", "OnTime", "Group"]].rename(columns={"order_id": "Order", "gmv": "GMV", "cm": "Margin"})
            st.caption(f"Individual orders at {pick_store}, {hlab(pick_hour)} (first 300)")
            st.dataframe(t4.style.map(red, subset=["Margin"]).format({"GMV": "₹{:.0f}", "Margin": "₹{:.1f}"}), hide_index=True, width="stretch")
        elif pick_store != "All stores":
            t3 = g[g.store_id == pick_store].groupby("hr").agg(Orders=("order_id", "count"), AOV=("gmv", "mean"), Margin=("cm", "mean"),
                                                               OnTime=("on_time", lambda s_: 100 * s_.mean())).reset_index().rename(columns={"hr": "Hour", "OnTime": "On-time %"})
            show(t3, ["Margin"])
        elif pick_city != "All cities":
            t2 = g[g.city == pick_city].groupby("store_id").apply(summ, include_groups=False).reset_index().rename(columns={"store_id": "Store"})
            show(t2, ["Night margin", "Day margin"])
        else:
            t1h = g.groupby("city").apply(summ, include_groups=False).reindex([c for c in order if c in g.city.unique()]).reset_index().rename(columns={"city": "City"})
            show(t1h, ["Night margin", "Day margin"])
st.markdown("<p class='note'>Source: Zippto orders (340,249 raw rows → 316,981 delivered, cleaned). Margin = net revenue − rider − packaging − night store cost (spread over each city's night orders).</p>", unsafe_allow_html=True)
