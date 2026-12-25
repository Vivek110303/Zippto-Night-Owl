import pandas as pd, numpy as np
from scipy import stats
from pipeline import con

U = con.sql("""
SELECT a.customer_id, a.experiment_group grp, c.city, date_diff('day', c.signup_date, DATE '2026-09-28') tenure,
 count(o.order_id) FILTER (NOT since_launch) pre_orders,
 coalesce(sum(o.gmv) FILTER (NOT since_launch),0) pre_gmv,
 count(o.order_id) FILTER (since_launch AND night) night_orders,
 count(o.order_id) FILTER (since_launch AND NOT night) day_orders,
 count(o.order_id) FILTER (since_launch) orders,
 coalesce(sum(o.cm) FILTER (since_launch AND night),0) night_cm_full,
 coalesce(sum(o.cm+o.store_cost) FILTER (since_launch),0) var_cm,
 coalesce(sum(o.gmv) FILTER (since_launch AND night),0) night_gmv,
 coalesce(sum(o.cm+o.store_cost) FILTER (since_launch AND night),0) night_var
FROM 'data/experiment_assignment.csv' a JOIN 'data/customers.csv' c USING(customer_id)
LEFT JOIN orders o USING(customer_id) GROUP BY ALL ORDER BY a.customer_id""").df()
U['converted'] = (U.night_orders > 0).astype(float)
U['repeat'] = np.where(U.night_orders > 0, (U.night_orders >= 2).astype(float), np.nan)
T, C = U[U.grp=='free_delivery'], U[U.grp=='control']

def diff(t, c):
    t, c = np.asarray(t, float), np.asarray(c, float)
    d = t.mean()-c.mean(); se = np.sqrt(t.var(ddof=1)/len(t)+c.var(ddof=1)/len(c))
    return dict(control=c.mean(), free=t.mean(), diff=d, lo=d-1.96*se, hi=d+1.96*se,
                lift_pct=100*d/abs(c.mean()), p=2*stats.norm.sf(abs(d/se)))

def ratio(num, den):
    """Per-order metric, delta method (users are the randomisation unit)."""
    out = []
    for g in (C, T):
        y, x = g[num].values, g[den].values; r = y.sum()/x.sum()
        out.append((r, np.var(y-r*x, ddof=1)/len(g)/x.mean()**2))
    d = out[1][0]-out[0][0]; se = np.sqrt(out[0][1]+out[1][1])
    return dict(control=out[0][0], free=out[1][0], diff=d, lo=d-1.96*se, hi=d+1.96*se,
                lift_pct=100*d/abs(out[0][0]), p=2*stats.norm.sf(abs(d/se)))

# randomisation
srm_p = stats.chisquare([len(C), len(T)]).pvalue
city_p = stats.chi2_contingency(pd.crosstab(U.city, U.grp)).pvalue
balance = pd.DataFrame({k: diff(T[k], C[k]) for k in ['pre_orders','pre_gmv','tenure']}).T

effects = pd.DataFrame({
 'Night conversion (share of users)': diff(T.converted, C.converted),
 'Night orders per user': diff(T.night_orders, C.night_orders),
 'Night repeat (of converters)*': diff(T.repeat.dropna(), C.repeat.dropna()),
 'Day orders per user': diff(T.day_orders, C.day_orders),
 'All orders per user': diff(T.orders, C.orders),
 'Night AOV (Rs)': ratio('night_gmv','night_orders'),
 'Night margin per order (Rs)': ratio('night_cm_full','night_orders'),
 'Night margin per user (Rs, incl. store)': diff(T.night_cm_full, C.night_cm_full),
 'Night margin per user (Rs, excl. store)': diff(T.night_var, C.night_var),
 'All-day margin per user (Rs, excl. store)': diff(T.var_cm, C.var_cm),
}).T

# pre-period adjusted (CUPED) frequency
th = np.cov(U.pre_orders, U.night_orders)[0,1]/U.pre_orders.var()
adj = U.night_orders - th*(U.pre_orders-U.pre_orders.mean())
cuped = diff(adj[U.grp=='free_delivery'], adj[U.grp=='control'])

# novelty: weekly night orders per assigned user
w = con.sql("SELECT customer_id, week, count(*) n FROM orders WHERE night AND since_launch GROUP BY 1,2").df()
P = w.pivot(index='customer_id', columns='week', values='n').reindex(U.customer_id).fillna(0)
weekly = []
for k in P.columns:
    d = diff(P[k].values[U.grp=='free_delivery'], P[k].values[U.grp=='control']); d['week']=int(k); weekly.append(d)
weekly = pd.DataFrame(weekly).set_index('week')
early, late = P[[9,10]].mean(axis=1).values, P[[13,14,15,16]].mean(axis=1).values
fade = diff((early-late)[U.grp=='free_delivery'], (early-late)[U.grp=='control'])
late_eff = diff(late[U.grp=='free_delivery'], late[U.grp=='control'])
