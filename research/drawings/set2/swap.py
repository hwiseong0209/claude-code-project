import sys, pandas as pd
SP = sys.argv[1]; sys.argv = ["x", SP]; g = {"__name__": "x"}; exec(open(f"{SP}/set2/wgen.py").read(), g); import numpy as np
Q = pd.read_pickle(f"{SP}/set2/sent.pkl"); W, D, N = g["W"], g["D"], 260; shown = [Q[1]["e"] + 26, Q[3]["e"]]; seen = lambda e, b: b - N < e + 26 and e < b
rng = np.random.default_rng(); tr = 0; new = None
while tr < 1500:
    tr += 1; e = int(rng.integers(N + 5, len(W) - 14)); d = W.index[e-1]
    if d < pd.Timestamp("2001-06-01") or d > pd.Timestamp("2019-12-01") or any(abs((d - t).days) < 100 for t in [pd.Timestamp(z) for z in ("2018-01-26", "2011-07-29", "2019-09-06", "2012-11-23", "2004-05-07", "2008-01-18", "2014-12-12", "2023-02-03", "2006-02-24", "2016-07-29")]): continue
    if any(seen(e, b) for b in shown) or seen(Q[3]["e"], e) or abs(e - Q[3]["e"]) < 30: continue
    s = 1000 / W.c.iloc[e-N] * rng.uniform(.6, 1.8); x = (W.iloc[e-N:e] * s).reset_index(drop=True); ls, v = g["two"](x)
    if len(ls) == 2 and ls[0][0] != "지지" and abs(v(ls[0])) <= .03 and .03 <= -v(ls[1]) <= .13 and x.h.max() / x.l.min() < 3.2: new = dict(e=e, s=s, x=x, ls=ls); break
print("시도", tr, new is not None)
if new: Q[4] = new; pd.to_pickle(Q, f"{SP}/set2/sent.pkl"); print(round(new["x"].c.iloc[-1]), g["draw"](new["x"], new["ls"], "4번 (나스닥 주봉 5년, 날짜와 가격은 바꿔서 가림)", f"{SP}/set2/week_4.png"))
