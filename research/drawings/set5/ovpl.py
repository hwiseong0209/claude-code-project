"""겹침 / FVG만: 3분할 매수, 손절·익절별 손익 (3배, 수수료 뺌, 전체 돈). 아무 날 = 같은 간격·같은 폭"""
import sys, numpy as np, pandas as pd
SP, k = sys.argv[1], sys.argv[2]; sys.argv = ["x", SP, "none"]; sys.path.insert(0, f"{SP}/sf"); import ov; R = ov.R
D, W, LN = ov.DT[k]; A = [D[c].values for c in "ohlc"] + [D.c.shift(1).values]; O, H, L, C, P = A; ix = D.index; rng = np.random.default_rng(4); rows = []
for j, e, kind, sk, bot, top, st, t, sv in ov.events(D, W, ov.levels(W, LN, .015, 3, True)):
    if kind == "지지대만" or ix[j] < pd.Timestamp("2000") or j + 25 > len(C): continue
    a = ix.searchsorted(W.index[t-1], side="right"); near = H[max(0, a-15):j+1].max(); lv = [top, (top + bot) / 2, bot]; low = min(bot, sv) if kind == "겹침" else bot
    for nm, s, tp in (("첫캔들/가까운 고점", st, near), ("첫캔들/+5%", st, top * 1.05), ("바닥-2%/가까운 고점", low * .98, near), ("바닥-2%/+5%", low * .98, top * 1.05)):
        z = R.walk(A, j, lv, s, tp, tp, "먼"); q = []
        for m in rng.integers(max(300, j - 500), min(len(C) - 132, j + 500), 15) if min(len(C) - 132, j + 500) > max(300, j - 500) else []:
            f = C[m] / top; w = R.walk(A, m + 1, [1e9] + [v * f for v in lv[1:]], s * f, tp * f, tp * f, "먼"); q.append(w[0]) if w else None
        if z: rows.append(dict(k=k, d=ix[j], kind=kind, rule=nm, pnl=z[0], rnd=np.mean(q) if q else np.nan, rw=np.mean(np.array(q) > 0) if q else np.nan))
pd.DataFrame(rows).to_pickle(f"{SP}/sf/ovpl_{k}.pkl")
