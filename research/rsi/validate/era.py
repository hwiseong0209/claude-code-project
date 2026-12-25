"""2010~2023이 나쁜 게 계산 방식 탓인가 + 출렁임별 + 비교 기준 + 20번 뒤 손해 확률"""
import sys, os, json, urllib.request as U, numpy as np, pandas as pd; sys.dont_write_bytecode = True; SP = sys.argv[1]; h = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [h]; from core import *; import old, calib_day as C
S = C.day("SOXL"); X = C.day("SOXX"); cl = lambda d: d.assign(l=np.minimum(d.o, d.c))
print("RSI 길이별 2010~2023 (저가 손절 / 종가 손절)", {n: f"{(g := old.go(S, n=n)).r[g.d < '2024'].mean():+.2%} / {(q := old.go(cl(S), n=n)).r[q.d < '2024'].mean():+.2%}" for n in (5, 6, 7, 8, 9, 10)})
print("RSI 길이별 2024~", {n: f"{(g := old.go(S, n=n)).r[g.d >= '2024'].mean():+.2%}" for n in (5, 6, 7, 8, 9, 10)})
g = old.go(S); vol = S.c.pct_change().abs().rolling(60).mean(); g["v"] = vol.shift(1).reindex(g.d).values; g["q"] = pd.cut(g.v, [0, .025, .035, .05, 1]); print("앞 60일 하루 움직임별", {str(k): f"{len(x)}번 {x.r.mean():+.2%} (2023까지 {x.r[x.d < '2024'].mean():+.2%} {int((x.d < '2024').sum())}번)" for k, x in g.groupby("q", observed=True)}, "지금", f"{vol.iloc[-1]:.1%}")
def cg(s): s = s / s.iloc[0]; return f"{s.iloc[-1] - 1:+,.0%} 낙폭 {(s / s.cummax() - 1).min():.0%}"
ma = (X.c > X.c.rolling(250).mean()).shift(1).reindex(S.index).ffill().fillna(False).astype(bool); sm = (1 + S.c.pct_change().fillna(0) * ma - ma.astype(int).diff().abs().fillna(0) * .001).cumprod()
for a, b in (("2010-03-15", "2023-12-31"), ("2024-02-01", "2026-12-31")): k = (g.d >= a) & (g.d <= b); print(a[:7], b[:7], "| 지수(SOXX) 보유", cg(X.c[a:b]), "| 속슬 보유", cg(S.c[a:b]), "| 단순 250일선 3배", cg(sm[a:b]), "| RSI 규칙 흉내", cg((1 + g.r[k]).cumprod()))
D = dict(pd.read_pickle(f"{SP}/x/yh60.pkl")); q = P(D["SOXL"]); T = go(q); real = R(T) - .001; o = g.r[g.d < "2024"].values - .001; rng = np.random.default_rng(1)
for n, v in (("요즘 3년처럼", real), ("2010~2023처럼", o), ("반반", None)):
    w = rng.choice(v, (20000, 20)) if v is not None else np.where(rng.random((20000, 1)) < .5, rng.choice(real, (20000, 20)), rng.choice(o, (20000, 20))); s = w.sum(1); c = w.cumsum(1); dd = (c - np.maximum(np.maximum.accumulate(c, 1), 0)).min(1); ok = ((w > 0).mean(1) >= .65) & (w.mean(1) > 0); print(f"20번 뒤 [{n}] 500만 기준 중간 {500 * np.median(s):+.0f}만, 나쁜 10% {500 * np.quantile(s, .1):+.0f}만, 손해 확률 {(s < 0).mean():.0%}, 도중 -175만 이상 {(dd <= -.35).mean():.0%}, 합격(65%·플러스) {ok.mean():.0%}")
