from pathlib import Path
import pandas as pd, plotly.express as px, streamlit as st

DATA = Path(__file__).parent / "data" / "orders_clean.parquet"

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
st.title("Zippto Night Owl")

@st.cache_data
def load():
    return pd.read_parquet(DATA)

if not DATA.exists():
    st.error(f"Data file not found: {DATA}. Upload data/orders_clean.parquet next to app.py.")
    st.stop()

d = load()
pick = st.sidebar.multiselect
for col, label in [("city", "City"), ("band", "Hour band"), ("grp", "Experiment group")]:
    sel = pick(label, sorted(d[col].unique()))
    if sel:
        d = d[d[col].isin(sel)]
lo, hi = st.sidebar.slider("Week (launch = 9)", 1, 16, (9, 16))
d = d[d.week.between(lo, hi)]
if d.empty:
    st.info("No orders match these filters.")
    st.stop()

def kpis(g):
    per_cust = g.groupby("customer_id").size()
    return {"Orders": len(g), "GMV (Rs)": g.gmv.sum(), "AOV (Rs)": g.gmv.mean(),
            "Margin / order (Rs)": g.cm.mean(), "Repeat rate %": 100 * (per_cust >= 2).mean(),
            "On-time %": 100 * (g.delivered_minutes <= g.promised_minutes).mean()}

for c, (k, v) in zip(st.columns(6), kpis(d).items()):
    c.metric(k, f"{v:,.0f}" if k in ("Orders", "GMV (Rs)") else f"{v:,.1f}")
st.caption("Margin = 22% x (GMV - discount) + delivery fee - rider - packaging - night store cost. "
           "Refunds are not deducted. Repeat rate = customers with 2+ orders within the current filter.")

metric = st.selectbox("Chart metric", list(kpis(d.head(1))))
split = st.radio("Split by", ["city", "band", "grp"], horizontal=True)
w = pd.DataFrame([{"week": wk, split: s, **kpis(g)} for (wk, s), g in d.groupby(["week", split])])
st.plotly_chart(px.line(w, x="week", y=metric, color=split, markers=True), width="stretch")

st.subheader("Drill-down: city > store > day > orders")
def table(g, col):
    st.dataframe(pd.DataFrame([{col: k, **kpis(x)} for k, x in g.groupby(col)]).round(1), hide_index=True)

table(d, "city")
city = st.selectbox("City", ["-"] + sorted(d.city.unique()))
if city != "-":
    c = d[d.city == city]
    table(c, "store_id")
    store = st.selectbox("Store", ["-"] + sorted(c.store_id.unique()))
    if store != "-":
        s = c[c.store_id == store]
        day = st.selectbox("Day", sorted(s.day.unique(), reverse=True))
        st.dataframe(s[s.day == day][["order_id", "ist", "grp", "gmv", "discount", "delivery_fee",
                     "rider_cost", "store_cost", "cm", "delivered_minutes"]], hide_index=True)
