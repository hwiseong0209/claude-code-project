"""한 번에 사되 비중을 줄여 낙폭을 같게 맞춘 것과 나눠 사기 비교."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/rsi"); from split2 import sim
b = pd.read_pickle(f"{SP}/rsi/b4.pkl"); mdd = lambda e: (e / np.maximum.accumulate(e) - 1).min()
S = {w: sim(b, add=("px", .9), w1=w) for w in np.arange(.3, 1.001, .02)}; D = {w: (mdd(e), e[-1] - 1, t.r.mean()) for w, (t, e) in S.items()}; base = sim(b)[0].set_index("d")
for nm, k in (("-5%", dict(add=("px", .05))), ("-7%", dict(add=("px", .07))), ("-10%", dict(add=("px", .1))), ("-12%", dict(add=("px", .12))), ("RSI28", dict(add=("rsi", 28))), ("RSI25", dict(add=("rsi", 25))), ("RSI22", dict(add=("rsi", 22)))):
    t, e = sim(b, **k); m = mdd(e); w = min(D, key=lambda x: abs(D[x][0] - m)); two = t.n == 2; print(f"{nm:6s} 평균 {t.r.mean():+.2%} 계좌 {e[-1] - 1:+.0%} 낙폭 {m:+.0%} | 한 번에 {w:.0%}만 넣으면 평균 {D[w][2]:+.2%} 계좌 {D[w][1]:+.0%} 낙폭 {D[w][0]:+.0%} | 두 번째까지 산 {two.sum()}번 {(t.r[two] > 0).mean():.0%} {t.r[two].mean():+.1%}, 한 번만 산 {(~two).sum()}번 {(t.r[~two] > 0).mean():.0%} {t.r[~two].mean():+.1%}")
for nm, k in (("한 번에", {}), ("-5%", dict(add=("px", .05))), ("-10%", dict(add=("px", .1))), ("RSI25", dict(add=("rsi", 25)))):
    t, e = sim(b, **k); print(nm, "진 것", [(f"{d + pd.Timedelta(hours=17):%y-%m-%d}", f"{r:+.1%}") for d, r in zip(t.d, t.r) if r <= 0], "20% 비중이면 한 번 손절", f"{t.r.min() * .2:+.1%}")
