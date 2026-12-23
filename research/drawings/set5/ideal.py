import sys, pandas as pd, numpy as np
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/sf"); sys.argv = ["x", SP, "x"]; import brk as B; R = B.R
q = pd.read_pickle(f"{SP}/sf/sent.pkl")[12]; s = q["s"]; D, W, _ = R.load(SP, "RUT"); e = q["r"]["i"] + 1; f0 = e - 103; x = W.iloc[f0:e+1] * s; b = (x.c - x.o).abs()
print((x.iloc[52:66]).round(0).assign(body=b.round(0)).to_string()); hits = [z for z in B.setups(W, 104, .015, .5) if f0 <= z[0] <= e]; print([(W.index[z[0]].date().isoformat(), [round(v * s) for v in z[1:5]], z[5]) for z in hits])
A = [D[c].values for c in "ohlc"] + [D.c.shift(1).values]
for z in hits:
    i, top, bot, st, r, m = z; a = D.index.searchsorted(W.index[i+1], side="right"); k = next(j for j in range(a, a + 130) if A[2][j] <= top); near = A[1][a-3:k+1].max(); lv = [top, (top + bot) / 2, bot]; print("닿은 날", D.index[k].date(), "그 전 고점", round(near * s), "저점", round(A[2][k:k+130].min() * s))
    for nm, tp in (("직전 고점", near), ("+10%", top * 1.1), ("26주", 1e9)): v = R.walk(A, k, lv, st, tp, tp, "먼"); print("  ", nm, f"{v[0]*100:+.1f}%", D.index[v[1]].date(), v[2])
D, W, _ = R.load(SP, "IXIC"); print("나스닥 최근", [(W.index[z[0]].date().isoformat(), [round(v) for v in z[1:5]], z[5]) for z in B.setups(W, 104, .015, None) if W.index[z[0]] > pd.Timestamp("2025-01-01")]); i = W.index.get_loc(pd.Timestamp("2026-04-17")); print((W.iloc[i-1:i+2].c - W.iloc[i-1:i+2].o).abs().round().tolist())
