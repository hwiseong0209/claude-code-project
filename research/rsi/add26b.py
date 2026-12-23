import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/rsi"); from add26 import sim, g; import split2
b = pd.read_pickle(f"{SP}/rsi/b4.pkl"); dd = lambda e: (e / np.maximum.accumulate(e) - 1).min(); D = {w: split2.sim(b, add=("px", .9), w1=w) for w in np.arange(.3, 1.001, .02)}
for v in (30, 28, 27.5, 27, 26.5, 26, 25.5, 25, 24, 22):
    t, e = sim(b, lv=v); q = t.n == 2; w = min(D, key=lambda x: abs(dd(D[x][1]) - dd(e))); print(f"다음 봉 & RSI<={v:<4}", f"{(t.r > 0).mean():.0%} 평균 {t.r.mean():+.2%} 질때 {t.r[t.r <= 0].mean():+.1%} 계좌 {e[-1] - 1:+.0%} 낙폭 {dd(e):+.0%} 하반기 {t.r[t.d >= '2026-07-01'].mean():+.1%} | 추매 {q.sum()}번 {(t.r[q] > 0).mean():.0%} | 흔들림 같은 한 번에 {w:.0%}: 평균 {D[w][0].r.mean():+.2%} 계좌 {D[w][1][-1] - 1:+.0%}")
t, _ = sim(b); q = t[t.n == 2]; print(sorted([(round(b.r.values[j], 2), f"{r:+.0%}") for j, r in zip(q.j2, q.r)]))
