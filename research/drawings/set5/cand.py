import sys, numpy as np, pandas as pd
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/sf"); import run as R
Q = pd.read_pickle(f"{SP}/set4/sent.pkl"); wk = lambda n: pd.Timedelta(weeks=n)
old = [(q["d"] - wk(260), q["d"]) for q in Q.values()]                     # 아직 답 안 한 7~9번: 그림 구간, 끝
done = [pd.Timestamp(z) for z in ("2008-07-11", "2006-10-06", "2014-06-06", "2016-04-01", "2019-04-05", "2018-01-26", "2011-07-29", "2012-11-23", "2004-05-07", "2019-09-06")]
x = pd.read_pickle(f"{SP}/sf/base.pkl").reset_index(drop=True); W = {k: R.load(SP, k)[1] for k in ("IXIC", "GSPC", "DJI", "RUT", "SOX")}
x["end"] = [W[t].index[i+1] for t, i in zip(x.t, x.i)]; LB = 104; ok = []
for j, r in x.iterrows():
    e = r.end
    if e < pd.Timestamp("2000-06-01") or r.top / r.bot - 1 < .01 or e > pd.Timestamp("2026-04-01") or any(abs((e - z).days) < 150 for z in done): continue
    if any(e - wk(LB) < d + wk(26) and d < e for a, d in old) or any(a < e + wk(26) and e < d for a, d in old): continue
    if pd.Timestamp("2020-01-01") <= e <= pd.Timestamp("2020-12-31"): continue
    ok.append(j)
c = x.loc[ok]; print(len(c), "개 후보, 연도별", c.end.dt.year.value_counts().sort_index().to_dict(), c.t.value_counts().to_dict()); c.to_pickle(f"{SP}/sf/cand.pkl")
D, w, LN = R.load(SP, "IXIC"); print("지금 나스닥", D.index[-1].date(), round(D.c.iloc[-1])); h, l = w.h.values, w.l.values; n = len(w); S = R.supports(w, LN)[n-1]; print("지지대", sorted({(s[0], round(s[1])) for s in S if s[1] < D.c.iloc[-1] * 1.02}))
for i in range(n - 60, n - 1):
    if l[i+1] > h[i-1] * 1.005: m = l[i+2:].min() if i + 2 < n else np.inf; print(w.index[i].date(), f"FVG {h[i-1]:,.0f}~{l[i+1]:,.0f} 첫 캔들 저점 {l[i-1]:,.0f}", "안 닿음" if m > l[i+1] else "일부 메움" if m > h[i-1] else "다 메움")
