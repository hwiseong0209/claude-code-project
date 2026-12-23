import sys, numpy as np, pandas as pd
SP = sys.argv[1]; sys.argv = ["x", SP, "none"]; sys.path.insert(0, f"{SP}/sf"); import ov
D, W, LN = ov.DT["IXIC"]; n = len(W)
for tol, nt in ((.015, 3), (.015, 2), (.02, 2)): print("지금 나스닥 가로", tol, nt, sorted({round(v) for _, v in ov.levels(W, None, tol, nt, False)[n-1]}))
H, L = W.h.values, W.l.values
print([(W.index[i].date().isoformat(), "고" if p == H[i] else "저", round(p)) for i in range(n - 110, n - 4) for p, ex in ((H[i], H[i-4:i+5].max()), (L[i], L[i-4:i+5].min())) if p == ex and 23500 < p < 25400])
# 겹치는 새 문제 후보
wk = lambda m: pd.Timedelta(weeks=m); LB = 104; Q = pd.read_pickle(f"{SP}/set4/sent.pkl"); old = [(q["d"] - wk(260), q["d"]) for q in Q.values()]; done = [pd.Timestamp(z) for z in ("2008-07-11", "2006-10-06", "2014-06-06", "2016-04-01", "2019-04-05", "2018-01-26", "2011-07-29", "2012-11-23", "2004-05-07", "2019-09-06", "2022-07-29")]; o = []
for k in ov.KS:
    D, W, LN = ov.DT[k]; LV = ov.levels(W, LN, .015, 3, False); b = (W.c - W.o).abs().values
    for i in range(300, len(W) - 28):
        top, bot = W.l.values[i+1], W.h.values[i-1]; e = W.index[i+1]
        if top / bot - 1 < .01 or not b[i] > b[i-1] + b[i+1] or e < pd.Timestamp("2000-06-01") or e > pd.Timestamp("2025-01-31") or any(abs((e - z).days) < 150 for z in done): continue
        s = [v for v in LV[i+2] if bot * .99 <= v[1] <= top * 1.005]
        if not s or any(e - wk(LB) < d + wk(26) and d < e for _, d in old) or any(p < e + wk(26) and e < d for p, d in old) or pd.Timestamp("2020-01-01") <= e <= pd.Timestamp("2021-06-01"): continue
        o.append(dict(t=k, i=i, end=e, top=top, bot=bot, st=W.l.values[i-1], sup=s[0]))
c = pd.DataFrame(o); c.to_pickle(f"{SP}/sf/cand12.pkl"); print("후보", len(c), c.groupby([c.end.dt.year, "t"]).size().to_dict() if len(c) else "")
