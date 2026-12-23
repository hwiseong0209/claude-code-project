import sys, numpy as np, pandas as pd
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/tp"); import drawer as DR
D = pd.read_pickle(f"{SP}/tp/ixic_daily.pkl"); W = DR.weekly(D); LN = DR.lines(W)
user = {"B": ("2011-07-29", 2673), "C": ("2018-02-02", 6518), "D": ("2012-11-16", 2750), "E": ("2004-05-14", 1845), "F": ("2008-01-18", 2356), "G": ("2014-12-12", 4247)}
for k, (d, u) in user.items():
    t = W.index.searchsorted(pd.Timestamp(d)); r = LN[t]
    if r is None: print(k, d, "자동 선 없음", f"(사용자 {u:,})"); continue
    m, c, a, tc = r; v = m * t + c
    print(f"{k} {d}: 자동 선 {v:,.0f} vs 사용자 {u:,} ({v/u-1:+.1%}) | 자동 시작점 {W.index[a].date()} {W.l.iloc[a]:,.0f}")
