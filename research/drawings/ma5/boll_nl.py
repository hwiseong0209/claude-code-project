import sys, numpy as np, pandas as pd; SP = sys.argv[1]; k = int(sys.argv[2]); RK = pd.read_pickle(f"{SP}/flag/rk{k}.pkl"); D = pd.read_pickle(f"{SP}/all/d{k}.pkl"); out = []
for t in RK:
    if t not in D or len(D[t]) < 260: continue
    d = D[t].astype(float); O, H, L, C = (d[x].values for x in "ohlc"); rk = RK[t].values[np.clip(np.searchsorted(RK.index.values, d.index.values, "right") - 1, 0, None)]; pc = np.r_[C[0], C[:-1]]; at = pd.Series(np.maximum(H - L, np.maximum(abs(H - pc), abs(L - pc)))).rolling(14).mean().values; lo = (d.c.rolling(20).mean() - 2 * d.c.rolling(20).std(ddof=0)).values; ma = d.c.rolling(200).mean().values
    for mx in (10, 9999):
        busy = -1
        for i in np.flatnonzero((rk <= 30) & (d.index >= "2021-12-22") & (C > ma) & (C < lo)):
            if i <= busy or i >= len(C) - 2: continue
            P = C[i]; s = P - 2 * at[i]; r = None
            for b in range(i + 1, min(len(C), i + mx + 1)):
                if L[b] <= s: r = min(O[b], s) / P - 1; break
                s = max(s, L[b])
            if r is None: r = C[b] / P - 1
            out.append((mx, rk[i], r - .002, b - i)); busy = b
pd.DataFrame(out, columns=["mx", "rk", "r", "n"]).to_pickle(f"{SP}/ma5/bnl{k}.pkl")
