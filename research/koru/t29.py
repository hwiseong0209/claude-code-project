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
for n, S0 in RU.items():
    s = [(d, i) for d, i in S0 if d in W]; no = [d for d, _ in S0 if d not in W]; v = {m: pd.Series([ex_(d, i, m) for d, i in s], dtype=float) for m in ("삼닉", "코루", "9:15")}; f = pd.Series([X[f"삼닉{i}"][d] for d, i in s], dtype=float); print(f"{n:14s} 전체 {len(S0)}번 중 살 수 있던 {len(s)}번 | 실제 삼닉매도 {g(v['삼닉'])} | 코루음봉 {g(v['코루'])} | 9:15 {g(v['9:15'])} || 같은 날 선물 {g(f)}")
    if n in ("닉스 1.5↑", "평균 1.3↑", "양봉 2개+평균 1.3↑"): print("     ", [(f"{d:%m-%d}", f"9:0{i}", f"{ex_(d, i, '삼닉'):+.1%}", f"선물 {X[f'삼닉{i}'][d]:+.1%}") for d, i in s])
e = [(W[d][15, 0] / W[d][3, 0]) - X["153"][d] - 1 - FEE for d in W]; print("실제-선물 9:03→9:15 차이 절대 중앙", f"{np.median(np.abs(e)):.2%}", "최대", f"{np.max(np.abs(e)):.2%}")
z = K[T("2026-09-10", "08:50"):T("2026-09-10", "17:10")]; print("9/10 실제 체결", [(f"{t:%H:%M}", c) for t, c in zip(z.index[:12], z.c[:12])], "...", [(f"{t:%H:%M}", c) for t, c in zip(z.index[-3:], z.c[-3:])])
