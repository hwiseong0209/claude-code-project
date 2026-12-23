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
def perp(x):
    k = day(x, B) if x >= B.index[0].date() else None
    return None if k is None else k.reindex(pd.date_range(T(x, "09:00"), T(x, "09:59"), freq="1min")).ffill()[["o", "h", "l", "c"]].values
def ab(x): q = sh(x); s = [z[["o", "c"]].values for z in q]; return (s[0] + s[1]) / 2
PW = {}; PA = {}
for x in X.index:
    p = perp(x)
    if p is not None and np.isfinite(p[:31]).all(): PW[x] = p; PA[x] = ab(x)
for nm, WW_, AA in (("실제 코루", W, A_), ("코루 선물", PW, PA)):
    rk = np.stack([np.diff(np.log(np.r_[w[0, 0], w[:30, 3]])) for w in WW_.values()]); ra = np.stack([np.diff(np.log(np.r_[AA[d][0, 0], AA[d][:30, 1]])) for d in WW_]); ok = np.isfinite(rk).all(1) & np.isfinite(ra).all(1); rk, ra = rk[ok], ra[ok]; big = np.abs(ra).max(1) < .1; rk, ra = rk[big], ra[big]; c = lambda a, b: np.corrcoef(a.ravel(), b.ravel())[0, 1]
    print("==", nm, len(rk), "일"); print("  1분 상관: 같은 분", f"{c(rk, ra):.2f}", "| 삼닉이 먼저", {f"{L}분": f"{c(rk[:, L:], ra[:, :-L]):+.2f}" for L in (1, 2, 3, 5)}, "| 코루가 먼저", {f"{L}분": f"{c(ra[:, L:], rk[:, :-L]):+.2f}" for L in (1, 2, 3)})
    a15, k15 = ra[:, :15].sum(1), rk[:, :15].sum(1); b = np.polyfit(a15, k15, 1); print("  9:00→9:15 상관", f"{np.corrcoef(a15, k15)[0, 1]:.2f}", "배수", f"{b[0]:.2f}", "같은 방향", f"{(np.sign(a15) == np.sign(k15)).mean():.0%}")
    a3, k3, k12, a12 = ra[:, :3].sum(1), rk[:, :3].sum(1), rk[:, 3:15].sum(1), ra[:, 3:15].sum(1)
    for t in (.002, .005): m = a3 >= t; print(f"  삼닉이 3분에 +{t:.1%}↑ {m.sum()}일: 그때 삼닉 {a3[m].mean():+.2%} 코루 이미 {k3[m].mean():+.2%} | 그 뒤 12분 삼닉 {a12[m].mean():+.2%} 코루 {k12[m].mean():+.2%} (오름 {(k12[m] > 0).mean():.0%})")
    lagk = k3 - b[0] * a3; m = a3 >= .002; print("  3분에 코루가 덜 따라온 날", f"{(lagk[m] < 0).sum()}일 그 뒤 {k12[m][lagk[m] < 0].mean():+.2%} 오름 {(k12[m][lagk[m] < 0] > 0).mean():.0%}", "| 더 오른 날", f"{(lagk[m] >= 0).sum()}일 {k12[m][lagk[m] >= 0].mean():+.2%} 오름 {(k12[m][lagk[m] >= 0] > 0).mean():.0%}")
    print("  산 뒤 12분, 삼닉이 더 오른 날 코루", f"{k12[a12 > 0].mean():+.2%} 오름 {(k12[a12 > 0] > 0).mean():.0%} ({(a12 > 0).sum()}일)", "| 삼닉이 내린 날", f"{k12[a12 <= 0].mean():+.2%} 오름 {(k12[a12 <= 0] > 0).mean():.0%} ({(a12 <= 0).sum()}일)")
