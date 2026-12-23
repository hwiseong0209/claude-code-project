import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/t14.py").read().split("rows = []")[0]); cut = pd.Timestamp("2026-10-01").date(); X = []
def ret(w, a, i, m):
    p, a0, on, j = w[i, 0], a[i, 0], False, i
    if m == "15": return w[15, 0] / p - 1 - FEE
    while j < 15 or (on and j < 30):
        if (a[j, 1] / a0 - 1 >= .005) if m == "삼닉" else (w[j, 1] >= p * 1.01): on = True
        b = (a[j, 1] < a[j, 0]) if m == "삼닉" else (w[j, 3] < w[j, 0]); j += 1
        if on and b: break
    return w[j, 0] / p - 1 - FEE
for x in [x for x in G.index if x >= pd.Timestamp("2026-06-02").date()]:
    k = day(x, B) if x >= B.index[0].date() else day(x, E, 3); k = day(x, yk) if k is None else k; q = sh(x)
    if k is None or q is None: continue
    w = k.reindex(pd.date_range(T(x, "09:00"), T(x, "09:59"), freq="1min")).ffill()[["o", "h", "l", "c"]].values; s = [z[["o", "c"]].values for z in q]; a = (s[0] + s[1]) / 2; r = dict(d=x)
    for i in (1, 2, 3): r[f"us{i}"], r[f"uh{i}"] = s[0][i, 0] - 1, s[1][i, 0] - 1; r[f"cs{i}"] = (1 + G.삼[x]) * s[0][i, 0] - 1; r[f"ch{i}"] = (1 + G.닉[x]) * s[1][i, 0] - 1; [r.__setitem__(f"{m}{i}", ret(w, a, i, m)) for m in ("삼닉", "코루", "15")]
    X.append(r)
X = pd.DataFrame(X); X.to_pickle(f"{SP}/koru/R25.pkl"); n = len(X); late = np.array([d >= cut for d in X.d]); A = {k: np.stack([X[f"{k}{i}"].values for i in (1, 2, 3)], 1) for k in ("us", "uh", "cs", "ch", "삼닉", "코루", "15")}; up = (A["us"] > 0) & (A["uh"] > 0); V = {"평균": (A["cs"] + A["ch"]) / 2, "둘 다": np.minimum(A["cs"], A["ch"]), "하나라도": np.maximum(A["cs"], A["ch"]), "삼전만": A["cs"], "닉스만": A["ch"], "9시보다": (A["us"] + A["uh"]) / 2}
XS = [-9, 0, .005, .01, .013, .015, .02, .025, .03, .04]; US = [.001, .002, .003, .004, .005, .007, .01]
def pick(M): f = M.any(1); return np.where(f)[0], M.argmax(1)[f]
def s(v): return f"{len(v):3d}번 {(v>0).mean():4.0%} {v.mean():+.2%}" if len(v) else "  없음"
P = {}
for kn, v in V.items():
    print("==", kn)
    for x in (US if kn == "9시보다" else XS):
        d, i = pick((v >= x) & up); P[kn, x] = (d, i); r = A["삼닉"][d, i]; print(f"  {x*100:+5.1f}%↑ {s(r)} t{r.mean()/r.std(ddof=1)*len(r)**.5:+.1f} | 10~12월 {s(r[late[d]])} | 6~9월 {s(r[~late[d]])} | 코루음봉 {s(A['코루'][d, i])} | 9:15 {A['15'][d, i].mean():+.2%}")
print("== 평균 구간별 (둘 다 9시 위)"); v = V["평균"]; d, i = pick(up); c = v[d, i]
for lo, hi in ((-9, -.02), (-.02, 0), (0, .01), (.01, .02), (.02, .03), (.03, .05), (.05, 9)): m = (c >= lo) & (c < hi); print(f"  {lo*100:+.0f}~{hi*100:+.0f}% {s(A['삼닉'][d, i][m])}")
print("== 평균 1.3↑인데 너무 많이 오른 날 빼기"); d, i = P["평균", .013]; c = v[d, i]; [print(f"  {h*100:.0f}% 미만 {s(A['삼닉'][d, i][c < h])} | 이상 {s(A['삼닉'][d, i][c >= h])}") for h in (.03, .04, .05, .07)]
rng = np.random.default_rng(1); K = [k for k in P if len(P[k][0]) >= 20]; tt = lambda R: np.array([(lambda r: r.mean() / r.std(ddof=1) * len(r) ** .5)(R[P[k][0], P[k][1]]) for k in K]); mm = lambda R: np.array([R[P[k][0], P[k][1]].mean() for k in K]); t0, m0 = tt(A["삼닉"]), mm(A["삼닉"]); b = t0.argmax(); sim = np.array([(lambda z: (tt(z).max(), mm(z).max()))(A["삼닉"][rng.permutation(n)]) for _ in range(1000)]); print("20번 이상 중 최고", K[b], f"t {t0[b]:.2f} 평균 {m0[b]:+.2%}", "| 섞었을 때 최고 t 중앙", round(np.median(sim[:, 0]), 2), "평균 중앙", f"{np.median(sim[:, 1]):+.2%}", "우연히 이만큼", f"t {(sim[:, 0] >= t0[b]).mean():.0%} 평균 {(sim[:, 1] >= m0.max()).mean():.0%}", "날", n)
z = pd.read_pickle(f"{SP}/koru/KORU_pol1m.pkl"); print("폴리곤 코루 1분", type(z), z.index[0], z.index[-1], len(set(z.between_time('09:00', '09:15').index.date)), "G", G.index[0], G.index[-1], list(G.columns))
