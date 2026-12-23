import sys, numpy as np, pandas as pd, re
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/sf"); import run as R
KS = ("IXIC", "GSPC", "DJI", "RUT", "SOX"); wk = lambda n: pd.Timedelta(weeks=n); LB = 104; Q = pd.read_pickle(f"{SP}/set4/sent.pkl"); old = [(q["d"] - wk(260), q["d"]) for q in Q.values()]
done = [pd.Timestamp(z) for z in ("2008-07-11", "2006-10-06", "2014-06-06", "2016-04-01", "2019-04-05", "2018-01-26", "2011-07-29", "2012-11-23", "2004-05-07", "2019-09-06", "2022-07-29")]; o = []
for k in KS:
    D, W, LN = R.load(SP, k); S = R.supports(W, LN); b = (W.c - W.o).abs().values
    for a, top, bot, st, i, hit in R.signals(D, W, S, "A"):
        e = W.index[i+1]
        if e < pd.Timestamp("2000-06-01") or e > pd.Timestamp("2025-01-31") or top / bot - 1 < .01 or not b[i] > b[i-1] + b[i+1] or any(abs((e - z).days) < 150 for z in done): continue
        if any(e - wk(LB) < d + wk(26) and d < e for _, d in old) or any(p < e + wk(26) and e < d for p, d in old) or pd.Timestamp("2020-01-01") <= e <= pd.Timestamp("2020-12-31"): continue
        o.append(dict(t=k, i=i, end=e, top=top, bot=bot, st=st, sup=hit[0], hits=len(hit)))
c = pd.DataFrame(o); c.to_pickle(f"{SP}/sf/cand11.pkl"); print(len(c), "개", c.end.dt.year.value_counts().to_dict() if len(c) else "")
