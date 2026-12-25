import pandas as pd, numpy as np
from pipeline import con
from experiment import U, diff
# A. Do night users order more in the day? Difference-in-differences vs never-night users
U['adopter'] = U.night_orders > 0
pre_w, post_w = 8, 8
U['chg'] = U.day_orders/post_w - U.pre_orders/pre_w
did_table = U.groupby('adopter')[['pre_orders','day_orders']].mean()
did = diff(U[U.adopter].chg, U[~U.adopter].chg)
# B. 4-week forecast: day-of-week profile x recent level; backtest on last 2 weeks
n = con.sql("SELECT day, count(*) n FROM orders WHERE night AND since_launch GROUP BY 1 ORDER BY 1").df()
n['day'] = pd.to_datetime(n.day); s = n.set_index('day').n
def fc(train, h):
    recent = train.iloc[-28:]; dow = recent.groupby(recent.index.dayofweek).mean()/recent.mean()
    idx = pd.date_range(train.index[-1]+pd.Timedelta(days=1), periods=h)
    return pd.Series(train.iloc[-14:].mean()*dow.reindex(idx.dayofweek).values, index=idx)
bt = fc(s.iloc[:-14], 14); mape = float((abs(bt.values-s.iloc[-14:].values)/s.iloc[-14:].values).mean()*100)
forecast = fc(s, 28)
resid = s.iloc[-28:] - s.iloc[-28:].groupby(s.index[-28:].dayofweek).transform('mean')
band = 1.96*resid.std()
