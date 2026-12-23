import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/t14.py").read().split("rows = []")[0]); R = pd.read_pickle(f"{SP}/koru/R23.pkl"); two = R.s1 & R.s2 & R.h1 & R.h2 & (R.up3 > 0); cut = pd.Timestamp("2026-10-01").date(); D_ = {}
def data(x):
    if x not in D_:
        k = day(x, B) if x >= B.index[0].date() else day(x, E, 3); k = day(x, yk) if k is None else k; q = sh(x); D_[x] = (k.reindex(pd.date_range(T(x, "09:00"), T(x, "09:59"), freq="1min")).ffill()[["o", "h", "l", "c"]].values, [z[["o", "c"]].values for z in q])
    return D_[x]
def run(x, i, kind, start):
    w, q = data(x); p = w[i, 0]; a0 = (q[0][i, 0] + q[1][i, 0]) / 2; on = start == 0; j = i
    while j < 15 or (on and start != 0 and j < 30) or (start == 0 and j < 30):
        r = [z[j, 1] - z[j, 0] for z in q]; av = (q[0][j, 1] + q[1][j, 1]) / 2
        if start and kind != "코루" and av / a0 - 1 >= start: on = True
        if kind == "코루" and w[j, 1] >= p * (1 + start): on = True
        bear = {"둘다": max(r) < 0, "하나": min(r) < 0, "평균": sum(r) < 0, "코루": w[j, 3] < w[j, 0]}[kind]; j += 1
        if on and bear: break
    return w[j, 0] / p - 1 - FEE, j - i
K = [("비교: 코루 +1% 뒤 코루 음봉", "코루", .01), ("ⓐ산 직후 둘 다 음봉", "둘다", 0), ("ⓑ산 직후 하나라도 음봉", "하나", 0), ("ⓒ산 직후 평균 음봉", "평균", 0)] + [(f"삼닉 평균 +{s:.1%} 뒤 {'평균' if k == '평균' else '둘 다'} 음봉", k, s) for s in (.003, .005, .007) for k in ("평균", "둘다")]
F = pd.read_pickle(f"{SP}/koru/R17.pkl"); f = F[(F.av >= .013) & (F.mn > 0)].drop_duplicates("d"); sets = {"㉮연속 양봉 2개": [(d, 3) for d in R.d[two]], "㉱㉮+1.3%↑": [(d, 3) for d in R.d[two & (R.av3 >= .013)]], "앞 규칙(1.3%↑·9시 위)": [(d, int(h[-2:])) for d, h in zip(f.d, f.h)], "아무 날 9:03": [(d, 3) for d in R.d]}
for n, s in sets.items():
    print("==", n, len(s))
    for l, k, st in K: o = [run(x, i, k, st) for x, i in s]; v = pd.Series([z[0] for z in o]); L = np.array([x >= cut for x, _ in s]); print(f"   {l:24s} {g(v)} 이길때 {v[v>0].mean():+.2%} 질때 {v[v<=0].mean():+.2%} 보유 {np.median([z[1] for z in o]):.0f}분 | 10~12월 {g(v[L])} 6~9월 {g(v[~L])}")
x = pd.Timestamp("2026-12-23").date(); print("오늘", {l: f"{run(x, 3, k, st)[0]:+.1%} {run(x, 3, k, st)[1]}분" for l, k, st in K})
