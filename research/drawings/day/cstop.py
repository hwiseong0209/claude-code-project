"""손절 비교: 저점에 닿으면 바로 / 캔들이 저점 아래에서 끝나면 그 종가에. 들어가는 곳 = 겹친 칸 위(한 번에) 또는 3번 나눠"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import eng as E; F = .001
X = pd.read_pickle(f"{SP}/day/bars2.pkl"); x = pd.read_pickle(f"{SP}/day/tri2.pkl"); x = x[x.et.notna()].reset_index(drop=True); W = {"5m": (100, 60), "15m": (60, 40), "60m": (35, 28)}
def wk(O, H, L, C, a, lv, st, tp, sd, lim, close):
    pos, n = [], len(lv)
    for j in range(a, min(len(C), a + lim)):
        new = False; adv, fav = (L[j], H[j]) if sd > 0 else (H[j], L[j])
        for m, q in enumerate(lv):
            if len(pos) == m and (q is None or sd * (adv - q) <= 0): pos.append(O[j] if q is None else (min(O[j], q) if sd > 0 else max(O[j], q))); new = True
        pn = lambda p_: sum(sd * (p_ / p - 1) - 2 * F for p in pos) / n
        if not close and sd * (adv - st) <= 0: return pn(st if new and sd * (pos[-1] - st) > 0 else (min(O[j], st) if sd > 0 else max(O[j], st))), j
        if close and sd * (C[j] - st) < 0: return pn(C[j]), j
        if not new and sd * (fav - tp) >= 0: return pn(max(O[j], tp) if sd > 0 else min(O[j], tp)), j
    return pn(C[j]), j
rows = []; rng = np.random.default_rng(2)
for r in x.itertuples():
    D = X[(r.tk, r.iv)]; O, H, L, C = (D[k].values for k in "ohlc"); n = len(C); lim, wait = W[r.iv]; sd = r.sd; j = next((y for y in range(r.i + 2, min(n - 5, r.i + 2 + wait)) if sd * ((L[y] if sd > 0 else H[y]) - r.et) <= 0), None)
    if j is None or sd * (O[j] - r.zb) <= 0: continue
    near = H[r.i:j+1].max() if sd > 0 else L[r.i:j+1].min(); lv3 = [r.et, (r.et + r.zb) / 2, r.zb + (r.et - r.zb) * .15]; d = dict(tk=r.tk, iv=r.iv, sd=sd, j=j, d=D.index[j], day=D.index[j].date(), cnt=r.cnt, trend=r.trend, three=r.three); q = np.arange(max(210, j - 1500), min(n - lim - 2, j + 1500)); q = rng.choice(q, min(12, len(q)), replace=False) if len(q) else q
    for nm, lv, cl in (("닿으면", [r.et], False), ("종가", [r.et], True), ("나눠닿으면", lv3, False), ("나눠종가", lv3, True)):
        z = wk(O, H, L, C, j, lv, r.zb, near, sd, lim, cl); d[nm], d["e" + nm] = z; d["r" + nm] = np.mean([wk(O, H, L, C, a + 1, [None] + [y * C[a] / r.et for y in lv[1:]], r.zb * C[a] / r.et, near * C[a] / r.et, sd, lim, cl)[0] for a in q]) if len(q) else np.nan
    rows.append(d)
y = pd.DataFrame(rows); y.to_pickle(f"{SP}/day/cstop.pkl"); q = y[y.cnt >= 3]
for l, z in (("전부", q), ("추세", q[q.trend]), ("추세+같은색", q[q.trend & q.three]), ("5분", q[q.iv == "5m"]), ("15분", q[q.iv == "15m"]), ("60분", q[q.iv == "60m"]), ("지지저항 없음", y[y.cnt < 3])):
    print(l)
    for t in ("닿으면", "종가", "나눠닿으면", "나눠종가"): w = E.nolap(z, t)[t].sort_values() * 100; print("   ", E.g(z, (t,)), f"최악 {w.min():+.1f} 상위3빼면 {w[:-3].mean():+.2f}")
print(q[q.tk == "SOXL"][["iv", "sd", "d", "닿으면", "종가", "나눠닿으면", "나눠종가"]].round(3).to_string())
