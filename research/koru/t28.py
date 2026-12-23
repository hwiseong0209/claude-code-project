import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/t14.py").read().split("rows = []")[0]); X = pd.read_pickle(f"{SP}/koru/R25.pkl"); H_ = ["09:05", "09:10", "09:15", "09:20", "09:30", "09:45", "10:00", "10:30", "11:00", "13:00"]; o = []; pk = []
def at(s, x, h): v = s[T(x, "08:55"):T(x, h)]; return v.iloc[-1] if len(v) and (T(x, h) - v.index[-1]).total_seconds() < 900 else np.nan
cl = lambda D: (D.o if "o" in D else D.iloc[:, 0]); KO, EW, SS, HH = cl(B), cl(E), cl(S), cl(H)
for _, r in X.iterrows():
    x = r.d
    if x > SS.index[-1].date() or np.isnan(at(SS, x, "13:00")): continue
    s = np.array([(at(SS, x, h) / at(SS, x, "09:00") + at(HH, x, h) / at(HH, x, "09:00")) / 2 for h in H_]); a = KO if x >= B.index[0].date() else EW; L = 1 if x >= B.index[0].date() else 3; k0 = at(a, x, "09:00"); k = np.array([1 + (at(a, x, h) / k0 - 1) * L for h in H_]); o.append(dict(d=x, s=s, k=k)); m = (SS[T(x, "09:00"):T(x, "13:00")] / at(SS, x, "09:00") + HH[T(x, "09:00"):T(x, "13:00")] / at(HH, x, "09:00")).dropna(); km = a[T(x, "09:00"):T(x, "13:00")]; pk.append(dict(d=x, 삼닉=m.idxmax(), 코루=km.idxmax()))
O = {z["d"]: z for z in o}; i0 = H_.index("09:15"); sig = []
for _, r in X.iterrows():
    for i in (1, 2, 3):
        if r[f"us{i}"] > 0 and r[f"uh{i}"] > 0 and (r[f"cs{i}"] + r[f"ch{i}"]) / 2 >= .013: sig.append((r.d, i)); break
GR = {"모든 날": list(O), "9:15에 삼닉 +1%↑": [d for d in O if O[d]["s"][i0] >= 1.01], "9:15에 삼닉 +0.5%↑": [d for d in O if O[d]["s"][i0] >= 1.005], "규칙대로 산 날": [d for d, _ in sig if d in O], "9:15에 삼닉 내린 날": [d for d in O if O[d]["s"][i0] < 1]}
for n, ds in GR.items():
    print("==", n, len(ds))
    for key, nm in (("s", "삼닉"), ("k", "코루")): M = np.stack([O[d][key] / O[d][key][i0] - 1 for d in ds]); print("  ", nm, "9:15 뒤", " ".join(f"{H_[j]} {np.nanmean(M[:, j]):+.2%}({(M[:, j] < 0).mean():.0%} 내림)" for j in range(i0 + 1, len(H_))))
P = pd.DataFrame(pk).set_index("d"); bins = [("9:00~9:15", 0, 15), ("9:16~9:30", 16, 30), ("9:31~10:00", 31, 60), ("10시 이후", 61, 999)]
for n in ("모든 날", "9:15에 삼닉 +1%↑", "규칙대로 산 날"): q = P.loc[GR[n]]; print("최고가 시각", n, {c: {l: f"{((mn := q[c].dt.hour * 60 + q[c].dt.minute - 540) >= a).mul(mn <= b).mean():.0%}" for l, a, b in bins} for c in ("삼닉", "코루")})
print("== 정리 시각별 규칙 성적: 코루 +1% 뒤 첫 음봉, 못 가면 그 시각 / 그냥 그 시각"); W = {}
for d, i in sig:
    k = day(d, B) if d >= B.index[0].date() else day(d, E, 3); k = day(d, yk) if k is None else k; W[d] = (k.reindex(pd.date_range(T(d, "09:00"), T(d, "09:59"), freq="1min")).ffill()[["o", "h", "l", "c"]].values, i)
def one(w, i, e):
    p, on, j = w[i, 0], False, i
    while j < e:
        if w[j, 1] >= p * 1.01: on = True
        j += 1
        if on and w[j - 1, 3] < w[j - 1, 0]: break
    return w[j, 0] / p - 1 - FEE
for e in (7, 10, 12, 15, 18, 20, 25, 30, 45, 59): a = pd.Series([one(w, i, e) for w, i in W.values()]); b = pd.Series([w[e, 0] / w[i, 0] - 1 - FEE for w, i in W.values()]); print(f"   9:{e:02d}  규칙 {g(a)} 제일 큰 손실 {a.min():+.1%} | 그냥 {g(b)} 제일 큰 손실 {b.min():+.1%}")
for t_ in ("KORU", "005930.KS", "000660.KS"):
    for iv in ("1m", "5m"):
        if (t_, iv) in Y: z = Y[t_, iv]; z = z[T("2026-12-23", "09:00"):]; print("오늘", t_, iv, len(z), "최고", z.h.max(), z.h.idxmax().strftime("%H:%M"), "9:15", at(z.o, pd.Timestamp("2026-12-23").date(), "09:15"), "끝", z.index[-1].strftime("%H:%M"), z.c.iloc[-1])
