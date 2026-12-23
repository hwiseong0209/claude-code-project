import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/t14.py").read().split("rows = []")[0]); X = pd.read_pickle(f"{SP}/koru/R25.pkl").set_index("d"); R = pd.read_pickle(f"{SP}/koru/R23.pkl").set_index("d"); K = pd.read_pickle(f"{SP}/koru/KORU_real_1m.pkl"); W, A_ = {}, {}
for x in X.index:
    k = K[T(x, "08:50"):T(x, "09:59")]
    if len(k[T(x, "09:00"):T(x, "09:15")]) < 10: continue
    k = k.reindex(pd.date_range(T(x, "08:50"), T(x, "09:59"), freq="1min")); k = k.assign(c=k.c.ffill()); k = k.assign(**{q: k[q].fillna(k.c) for q in "ohl"}); W[x] = k[T(x, "09:00"):][["o", "h", "l", "c"]].values; q = sh(x); s = [z[["o", "c"]].values for z in q]; A_[x] = (s[0] + s[1]) / 2
print("살 수 있던 날", len(W), min(W), max(W), "요일", pd.Series([d.weekday() for d in W]).value_counts().sort_index().to_dict())
def ex_(x, i, m):
    w, a = W[x], A_[x]; p, a0, on, j = w[i, 0], a[i, 0], False, i
    if m == "9:15": return w[15, 0] / p - 1 - FEE
    while j < 15 or (on and j < 30):
        if (a[j, 1] / a0 - 1 >= .005) if m == "삼닉" else (w[j, 1] >= p * 1.01): on = True
        b = (a[j, 1] < a[j, 0]) if m == "삼닉" else (w[j, 3] < w[j, 0]); j += 1
        if on and b: break
    return w[j, 0] / p - 1 - FEE
def first(f): return [(d, i) for d, r in X.iterrows() for i in [next((i for i in (1, 2, 3) if r[f"us{i}"] > 0 and r[f"uh{i}"] > 0 and f(r[f"cs{i}"], r[f"ch{i}"])), None)] if i]
two = R.s1 & R.s2 & R.h1 & R.h2 & (R.up3 > 0); RU = {"아무 날 9:03": [(d, 3) for d in X.index], "둘 다 9시 위": first(lambda s, h: True), "닉스 1.5↑": first(lambda s, h: h >= .015), "닉스 1.3↑": first(lambda s, h: h >= .013), "평균 1.3↑": first(lambda s, h: (s + h) / 2 >= .013), "평균 1↑": first(lambda s, h: (s + h) / 2 >= .01), "둘 다 1↑": first(lambda s, h: min(s, h) >= .01), "양봉 2개 9:03": [(d, 3) for d in X.index if two.get(d, False)], "양봉 2개+평균 1.3↑": [(d, 3) for d in X.index if two.get(d, False) and (X.cs3[d] + X.ch3[d]) / 2 >= .013]}
df = []
rng = np.random.default_rng(3); a = np.array([ex_(d, 3, "삼닉") for d in W]); s = np.array([ex_(d, i, "삼닉") for d, i in RU["평균 1.3↑"] if d in W]); allp = np.array([X[f"삼닉{i}"][d] for d, i in RU["평균 1.3↑"]])
print("아무 날 매일(실제)", g(pd.Series(a)), "최악", f"{a.min():+.1%}", "29번 복리", f"{np.prod(1 + a) - 1:+.1%}"); print("규칙(실제 6번)", np.round(s * 100, 1), "복리", f"{np.prod(1 + s) - 1:+.1%}"); print("규칙(선물 31번)", g(pd.Series(allp)), "최악", f"{allp.min():+.1%}", "복리", f"{np.prod(1 + allp) - 1:+.1%}")
for n, v, k in (("매일 17번/월×12", a, 204), ("규칙 4번/월×12, 선물 31번 기준", allp, 48)):
    e = np.array([np.prod(1 + rng.choice(v, k)) - 1 for _ in range(4000)]); print(n, "1년 중앙", f"{np.median(e):+.0%}", "나쁜 5%", f"{np.quantile(e, .05):+.0%}", "손해 확률", f"{(e < 0).mean():.0%}")
for slip in (.001, .002, .003): print("살 때·팔 때 합쳐", f"{slip:.1%} 더 불리하면 규칙 평균", f"{(allp - slip).mean():+.2%}", "아무 날", f"{(a - slip).mean():+.2%}")
