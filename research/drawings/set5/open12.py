import sys, numpy as np, pandas as pd
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/sf"); import run as R
q = pd.read_pickle(f"{SP}/sf/sent.pkl")[12]; r, s = q["r"], q["s"]; D, W, LN = R.load(SP, r["t"]); i = r["i"]; F = .001
A = [D[c].values for c in "ohlc"] + [D.c.shift(1).values]; O, H, L, C, P = A; ix = D.index; a = ix.searchsorted(W.index[i+1], side="right"); top, bot, st = r["top"], r["bot"], r["st"]; hi = H[a-10:a].max(); f = lambda v: f"{v*s:,.0f}"
print(r["t"], q["end"].date(), "FVG", f(bot), f(top), "손절", f(st), "전고점", f(hi)); lv = [top, (top + bot) / 2, bot]
k = next((j for j in range(a, min(len(D), a + 65)) if L[j] <= top), None); print("처음 닿은 날", ix[k].date() if k else None)
if k:
    pos = []
    for j in range(k, k + 130):
        for m, v in enumerate(lv):
            if len(pos) == m and L[j] <= v: pos.append(min(O[j], v)); print("  매수", m + 1, ix[j].date(), f(pos[-1]))
        if L[j] <= st: print("손절", ix[j].date(), f(min(O[j], st))); break
        if H[j] >= hi and j > k: print("익절", ix[j].date(), f(max(O[j], hi))); break
    for nm, tp in (("전고점", hi), ("+5%", top * 1.05), ("끝까지(26주)", 1e9)): z = R.walk(A, k, lv, st, tp, tp, "먼"); print(nm, f"{z[0]*100:+.1f}%", ix[z[1]].date(), "몇 번", z[2])
    z = R.walk(A, k, lv, bot * .98, hi, hi, "먼"); print("손절을 FVG 바닥 -2%로", f"{z[0]*100:+.1f}%", ix[z[1]].date())
z = R.walk(A, a, [1e9], st, hi, hi, "먼"); print("바로 샀으면", f"{z[0]*100:+.1f}%", ix[z[1]].date()); w = D.iloc[a:a+130] * s; print("26주 최고", round(w.h.max()), w.h.idxmax().date(), "최저", round(w.l.min()), w.l.idxmin().date(), "마지막", round(w.c.iloc[-1])); print((W.iloc[i+2:i+28] * s).round(0).to_string())
