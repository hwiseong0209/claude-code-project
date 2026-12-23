import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/t14.py").read().split("rows = []")[0]); R = pd.read_pickle(f"{SP}/koru/R17.pkl"); cut = pd.Timestamp("2026-10-01").date(); TG = [round(i / 1000, 3) for i in range(1, 31)]; SL = [.005, .01, .015, .02, .03, 9]; C_ = {}
def bars(x, h):
    if x not in C_: k = day(x, B) if x >= B.index[0].date() else day(x, E, 3); k = day(x, yk) if k is None else k; C_[x] = k.reindex(pd.date_range(T(x, "09:00"), T(x, "09:59"), freq="1min")).ffill()[["o", "h", "l", "c"]].values
    i = int(h[-2:]); w = C_[x][i:31]; return w / w[0, 0] - 1, i
def sim(w, i, tg, mode, sl, cap):
    n = cap - i; on = False
    for j in range(n):
        o, hh, l, c = w[j]
        if l <= -sl: return min(o, -sl) - FEE
        if hh >= tg:
            if mode == "바로": return max(o, tg) - FEE
            on = True
        if on and c < o: return w[j + 1][0] - FEE
    return w[n][0] - FEE
sets = {"규칙": R[(R.av >= .013) & (R.mn > 0)].drop_duplicates("d"), "아무날": R[R.h == "09:02"]}; out = []
for nm, q in sets.items():
    W = [(d, *bars(d, h)) for d, h in zip(q.d, q.h)]
    for tg in TG:
        for mode in ("바로", "음봉"):
            for sl in SL:
                for cap in (15, 30):
                    for d, w, i in W: out.append((nm, d, tg, mode, sl, cap, sim(w, i, tg, mode, sl, cap)))
D = pd.DataFrame(out, columns=["nm", "d", "tg", "mode", "sl", "cap", "r"]); D["late"] = D.d >= cut; D.to_pickle(f"{SP}/koru/R21.pkl"); A = D[(D.nm == "규칙") & (D.sl == 9)]
P = A.groupby(["mode", "cap", "tg"]).r.agg(["mean", lambda v: (v > 0).mean()]); L = A.groupby(["mode", "cap", "tg", "late"]).r.mean().unstack(); L.columns = ["6~9월", "10~12월"]; X = D[(D.nm == "아무날") & (D.sl == 9)].groupby(["mode", "cap", "tg"]).r.mean(); F = P.join(L); F["아무날"] = X; F.columns = ["평균", "승률", "6~9월", "10~12월", "아무날"]; F["옆평균"] = F.groupby(level=[0, 1]).평균.transform(lambda v: v.rolling(7, center=True, min_periods=4).mean())
for k in (("바로", 15), ("음봉", 15), ("바로", 30), ("음봉", 30)): print("==", k); print((F.loc[k] * 100).round(2).assign(승률=lambda z: z.승률.round(0)).T.to_string())
S_ = D[D.nm == "규칙"].groupby(["mode", "cap", "sl", "tg"]).r.mean().unstack("sl"); print("손절별(9:15) 목표 구간 평균"); [print(m, f"{a}~{b}%", {f"손{c*100:g}" if c < 5 else "없음": f"{S_.loc[(m, 15)].loc[a/100:b/100+1e-9, c].mean():+.2%}" for c in SL}) for m in ("바로", "음봉") for a, b in ((.5, 1), (1, 1.5), (1.5, 2), (2, 3))]
for m in ("바로", "음봉"):
    for cap in (15, 30): z = F.loc[(m, cap)]; e, l = z["6~9월"].rolling(7, center=True, min_periods=4).mean().idxmax(), z["10~12월"].rolling(7, center=True, min_periods=4).mean().idxmax(); print("교차", m, cap, f"6~9월 최고 {e:.1%} → 10~12월 {z['10~12월'][e]:+.2%} | 10~12월 최고 {l:.1%} → 6~9월 {z['6~9월'][l]:+.2%}")
