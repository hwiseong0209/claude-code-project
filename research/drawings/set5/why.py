"""큰 가운데 캔들 FVG: 되돌아온 비율, 안 기다리고 바로 샀을 때(다음 주 첫날 시가, 손절 첫 캔들 저점), 손절폭"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/sf"); import run as R
F = .001; rows = []
for k in ("IXIC", "GSPC", "DJI", "RUT", "SOX"):
    D, W, LN = R.load(SP, k); h, l = W.h.values, W.l.values; b = (W.c - W.o).abs().values; ix = D.index; A = [D[c].values for c in "ohlc"] + [D.c.shift(1).values]; O, H, L, C, P = A; rng = np.random.default_rng(5)
    for i in range(60, len(W) - 1):
        top, bot = l[i+1], h[i-1]
        if top / bot - 1 <= .005 or W.index[i] < pd.Timestamp("2000"): continue
        a = ix.searchsorted(W.index[i+1], side="right")
        if a + 135 > len(D): continue
        big = b[i] > b[i-1] + b[i+1]; t = next((j for j in range(a, a + 65) if L[j] <= top), None); fu = np.prod(1 + 3 * (C[a:a+65] / P[a:a+65] - 1)) * (C[a-1] / C[a-1]) - 1
        near = O[a] * 9; z = R.walk(A, a, [1e9], l[i-1], near, near, "먼"); st = l[i-1] / O[a]; q = []
        for m in rng.integers(max(2, a - 500), min(len(D) - 135, a + 500), 15): w = R.walk(A, m + 1, [1e9], C[m] * st, 1e9, 1e9, "먼"); q.append(w[0]) if w else None
        rows.append(dict(k=k, d=W.index[i], big=big, ret=t is not None, dn=1 - l[i-1] / top, now=z[0] if z else np.nan, rnd=np.mean(q) if q else np.nan, run13=C[a+64] / C[a-1] - 1, wk=(t - a) / 5 if t else np.nan))
x = pd.DataFrame(rows)
for lab, y in (("2000~", x), ("2013~", x[x.d >= "2013"]), ("나스닥", x[x.k == "IXIC"])):
    for g, z in y.groupby("big"): print(lab, "큰 가운데" if g else "작은 가운데", len(z), f"되돌아옴 {z.ret.mean():.0%} (중앙 {z.wk.median():.1f}주) 손절폭 {z.dn.median():.1%} | 13주 뒤 지수: 온 것 {z[z.ret].run13.mean():+.1%} 안 온 것 {z[~z.ret].run13.mean():+.1%} | 바로 사서 26주(손절만) {(z.now>0).mean():.0%} {z.now.mean()*100:+.1f} 아무날 {z.rnd.mean()*100:+.1f}")
