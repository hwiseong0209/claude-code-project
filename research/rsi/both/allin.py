"""속슬 신호에 전액을 쓸 때: 들고 있는 동안까지 본 낙폭, 돈 흐름, 앞으로 1년(약 22번) 무작위 뽑기"""
import sys, os, numpy as np, pandas as pd; sys.dont_write_bytecode = True; SP = sys.argv[1]; W = 2000; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from both import sim, bars
def path(z, A):
    b = bars(z, 4).c; zt = z.index.tz_localize(None); zc = z.c.values; eq = 1.; E = []; H = 0
    for x in A.itertuples():
        i, j = zt.searchsorted(x.d), zt.searchsorted(x.e); px = zc[i:j]; h = np.full(len(px), .5 * 1.); v = .5 * (px / x.p - 1)
        if x.n == 2: t2 = b[b.index >= x.d]; t2 = b.index[(b.index >= x.d)]; k = next(q for q in t2 if q in b.index and z.c[(zt >= q) & (zt < q + pd.Timedelta(hours=4))].size); t = k + pd.Timedelta(hours=4); p2 = b[k]; m = zt[i:j] >= t; v = v + np.where(m, .5 * (px / p2 - 1), 0)
        E += list(zip(zt[i:j], eq * (1 + v))); H += (x.e - x.d).total_seconds(); eq *= 1 + x.r; E.append((x.e, eq))
    s = pd.Series([a[1] for a in E], pd.DatetimeIndex([a[0] for a in E])); dd = s / np.maximum(1, s.cummax()) - 1; return s, dd, H / (zt[-1] - zt[0]).total_seconds()
J = pd.read_pickle(f"{SP}/x/J.pkl"); Y = pd.read_pickle(f"{SP}/x/yh60.pkl")[0][1]
for n, z in (("1분봉 2년", J), ("야후 시간봉 2.9년(대략)", Y)):
    A = sim(z, "A"); s, dd, h = path(z, A); r = A.r.values; w = dd.idxmin(); pk = s[:w].idxmax(); print(n, f"{len(r)}번 → {W * s.iloc[-1]:,.0f}만 | 들고 있는 중 낙폭 {dd.min():.0%} {pk:%y-%m-%d} {W * s[pk].max() if hasattr(s[pk], 'max') else W * s[pk]:,.0f}만 → {w:%y-%m-%d} 시작돈 최저 {W * s.min():,.0f}만 {s.idxmin():%y-%m-%d} | 들고 있는 시간 {h:.0%}"); print("   진 것", [(f"{d:%y-%m-%d}", f"{x:+.1%}", f"{W * x:+,.0f}만", int(k)) for d, x, k in zip(A.d, r, A.n) if x <= 0]); print("   전액복리 거래기준", f"{np.prod(1 + r) - 1:+.0%}")
R = sim(Y, "A").r.values; g = np.random.default_rng(3)
for n, v in (("과거 그대로", R), ("평균이 +1%로 줄면", R - R.mean() + .01), ("평균이 0이면(다른 종목처럼)", R - R.mean())):
    x = 1 + g.choice(v, (20000, 22)); e = x.cumprod(1); d = (e / np.maximum(1, np.maximum.accumulate(e, 1))).min(1) - 1; print("1년 22번", n, f"중간 {W * np.median(e[:, -1]):,.0f}만 손해 확률 {(e[:, -1] < 1).mean():.0%} 하위10% {W * np.quantile(e[:, -1], .1):,.0f}만 | 중간에 -30% 넘게 {(d <= -.3).mean():.0%}")
