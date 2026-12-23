import sys, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/v22")
from leader import px, r252, leader, NAS, NAME
q = px["QQQ"]
EV = [("2004-11-18", -2.3, 0.0), ("2008-04-01", 23.6, 19.7), ("2010-09-16", 37.9, 10.3), ("2011-08-31", 18.6, 27.8), ("2011-10-28", -14.8, 2.8), ("2015-10-22", -0.2, 0.9),
      ("2016-07-18", 7.0, 2.2), ("2019-01-07", 31.0, 15.2), ("2019-06-20", -6.2, 3.0), ("2020-03-26", 61.5, 66.4), ("2022-03-18", -28.2, -36.7), ("2025-04-09", 42.9, 30.1), ("2026-04-13", 47.5, -0.7), ("2026-12-01", np.nan, np.nan)]
rows = []
for d, res, rel in EV:
    k = px.index.get_loc(px.index[px.index.searchsorted(pd.Timestamp(d), side="right") - 1])
    lo_k = k - 19 + int(np.argmin(q.iloc[k - 19:k + 1].to_numpy()))
    L, Lr = leader(NAS, px.index[k]); l = px[L]
    hi = l.iloc[k - 251:k + 1].max(); qhi = q.iloc[k - 251:k + 1].max()
    rows.append(dict(신호일=d, 주도=NAME[L], 주도1년=Lr * 100, 결과TQQQ=res, 차이v18=rel,
        주도60일_vsQQQ=((l.iloc[k] / l.iloc[k - 60]) - (q.iloc[k] / q.iloc[k - 60])) * 100,
        주도고점대비=(l.iloc[k] / hi - 1) * 100, QQQ고점대비=(q.iloc[k] / qhi - 1) * 100,
        주도200선=(l.iloc[k] / l.iloc[k - 199:k + 1].mean() - 1) * 100,
        반등중_주도vsQQQ=((l.iloc[k] / l.iloc[lo_k]) - (q.iloc[k] / q.iloc[lo_k])) * 100,
        주도바닥_QQQ바닥보다=(l.iloc[k - 19:k + 1].idxmin() - q.iloc[k - 19:k + 1].idxmin()).days))
pd.set_option("display.width", 250); print(pd.DataFrame(rows).round(1).to_string(index=False))
