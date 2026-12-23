"""하루 안에 끝내는 방법: 시가 돌파, 첫 봉 방향, 전날 고점 돌파, 저점 쓸고 회복, VWAP 회복·눌림, 갭 되돌림. 하루 1번, 장 마감 전 정리."""
import sys, numpy as np, pandas as pd; from multiprocessing import Pool; SP, _, grp = sys.argv[1], sys.argv[2], sys.argv[3]; sys.path.insert(0, f"{SP}/pf"); import intraf as I
STP = ["반대편", "절반", "0.05일", "0.1일", "0.2일", "0.4일"]; EXT = ["마감", "2R", "3R", "5R", "10R"]
def mat(t, sd):
    d = I.load(t); d["day"] = d.index.date; d["k"] = ((d.index.hour * 60 + d.index.minute - 570) // 5); g = {z: d.pivot(index="day", columns="k", values=z).reindex(columns=range(78)) for z in "ohlcv"}; ok = g["c"].notna().sum(axis=1) >= 70; g = {z: a[ok] for z, a in g.items()}; c = g["c"].ffill(axis=1).bfill(axis=1); O, H, L = (g[z].where(g[z].notna(), c).values for z in "ohl"); C, V = c.values, g["v"].fillna(0).values
    return (O, H, L, C, V, c.index) if sd == "롱" else (1/O, 1/L, 1/H, 1/C, V, c.index)
def one(a):
    t, sd = a; O, H, L, C, V, days = mat(t, sd); n = len(C); fee = float(__import__("os").environ["FEE"]); r = np.arange(n); dh, dl, dc, do = H.max(1), L.min(1), C[:, -1], O[:, 0]; pc = np.r_[np.nan, dc[:-1]]; ph = np.r_[np.nan, dh[:-1]]; pl = np.r_[np.nan, dl[:-1]]; tr = np.fmax(dh - dl, np.fmax(abs(dh - pc), abs(dl - pc))); atr = pd.Series(tr).rolling(14).mean().shift().values; ma = pd.Series(dc).rolling(20).mean().shift().values
    vw = (V * (H + L + C) / 3).cumsum(1) / np.maximum(V.cumsum(1), 1); gap = do / pc - 1; rv = V[:, 0] / pd.Series(V[:, 0]).rolling(14).mean().shift().values
    F = {"전체": gap > -9, "갭 같은쪽": gap > .003, "갭 반대쪽": gap < -.003, "20일선 위": pc > ma, "20일선 아래": pc < ma, "거래량1.5배": rv > 1.5, "거래량3배": rv > 3, "20일선위+갭+거래량": (pc > ma) & (gap > .003) & (rv > 1.5), "전날 급락": pc / np.r_[np.nan, pc[:-1]] - 1 < -.02, "전날 급등": pc / np.r_[np.nan, pc[:-1]] - 1 > .02}
    S = {}
    first = lambda m: (np.where(m.any(1), m.argmax(1), -1))
    for N in (1, 3, 6, 12):
        hi, lo = H[:, :N].max(1), L[:, :N].min(1); m = H > hi[:, None]; m[:, :N] = False; m[:, 66:] = False; k = first(m); S[f"시가돌파{N*5}분"] = (k, np.where(k >= 0, np.maximum(O[r, k], hi), np.nan), lo, True)
        up = C[:, N-1] > O[:, 0]; k = np.where(up, N, -1); S[f"첫{N*5}분 방향"] = (k, np.where(up, O[:, N], np.nan), lo, True)
    m = (H > ph[:, None]); m[:, 66:] = False; k = first(m); k = np.where(do > ph, -1, k); S["전날고점돌파"] = (k, np.where(k >= 0, np.maximum(O[r, k], ph), np.nan), np.where(k >= 0, np.array([L[i, :max(1, j)].min() for i, j in enumerate(k)]), np.nan), True)
    run = np.minimum.accumulate(L, 1); m = (run < pl[:, None]) & (C > pl[:, None]); m[:, 60:] = False; k = first(m); k2 = np.where(k >= 0, k + 1, -1); S["전날저점쓸고회복"] = (k2, np.where(k >= 0, O[r, k2], np.nan), run[r, np.maximum(k, 0)], True)
    b = C < vw; b6 = np.zeros_like(b); b6[:, 6:] = np.all([b[:, 6-j:78-j] for j in range(1, 7)], axis=0); m = b6 & (C > vw); m[:, 60:] = False; k = first(m); k2 = np.where(k >= 0, k + 1, -1); S["VWAP회복"] = (k2, np.where(k >= 0, O[r, k2], np.nan), run[r, np.maximum(k, 0)], True)
    pv = np.c_[vw[:, :1], vw[:, :-1]]; m = (L <= pv) & (np.all(C[:, 3:6] > vw[:, 3:6], axis=1))[:, None]; m[:, :6] = False; m[:, 60:] = False; k = first(m); S["VWAP눌림"] = (k, np.where(k >= 0, np.minimum(O[r, k], pv[r, k]), np.nan), run[r, np.maximum(k - 1, 0)], True)
    k = np.where(gap < -.005, 0, -1); S["갭하락 시가매수"] = (k, np.where(k == 0, do, np.nan), np.full(n, np.nan), True)
    last = C[:, 71] > pc * 1.005; k = np.where(last, 72, -1); S["마지막30분 추세"] = (k, np.where(last, O[:, 72], np.nan), np.full(n, np.nan), True)
    nm, X = [], []
    for s, (k, P, B, eb) in S.items():
        for st in STP:
            Sx = B if st == "반대편" else (P + B) / 2 if st == "절반" else P - float(st[:-1]) * atr; Sx = np.where(Sx < P * .9995, Sx, np.nan); Rk = P - Sx
            for x in EXT:
                live = (k >= 0) & np.isfinite(P) & np.isfinite(Sx); q = np.full(n, np.nan); T = P + float(x[:-1]) * Rk if x != "마감" else np.full(n, np.inf)
                for j in range(78):
                    on = live & (j >= k); e = j == k; so = on & (L[:, j] <= Sx); q[so] = (np.where(e, Sx, np.minimum(O[:, j], Sx)) / P)[so] - 1; live &= ~so; to = on & ~so & (H[:, j] >= T) & ~(e & (s == "VWAP눌림")); q[to] = (np.where(e, T, np.maximum(O[:, j], T)) / P)[to] - 1; live &= ~to
                q[live] = C[live, 77] / P[live] - 1; nm.append((s, st, x)); X.append(q - fee)
    X = np.array(X, np.float32); M = np.array([np.nan_to_num(f).astype(bool) for f in F.values()]); d = np.array([str(z) for z in days]); import eng; return sd, list(F), nm, np.stack([eng.stat(M[:, z], X[:, z]) for z in (d < I.CUT, d >= I.CUT)])
if __name__ == "__main__":
    R = {}; T = I.DEV if grp == "dev" else I.NEW
    with Pool(4) as p:
        for sd, f, nm, s in p.imap_unordered(one, [(t, s) for t in T for s in ("롱", "숏")]): R[sd] = R.get(sd, 0) + s
    pd.to_pickle(([(z, "-") for z in f], nm, R), f"{SP}/pf/orb_{grp}_{__import__("os").environ["TAG"]}.pkl"); print("조합", len(f) * len(nm) * 2)
