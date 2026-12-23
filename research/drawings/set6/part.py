"""분할 익절: 직전 고점까지 거리의 f 지점(또는 손절폭의 n배)에서 70% 팔고 나머지는 평단 손절, 직전 고점에서 다 팖. 첫 손절 = 닿으면 / 종가"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri5 as T3, eng as E; F = .001
LIM = {"5m": 100, "10m": 80, "15m": 60, "30m": 45, "60mx": 35}
def wk(O, H, L, C, a, px, st, tp, t1, sd, lim, close, frac=.7):
    got, left, s = 0., 1., st; pn = lambda q: sd * (q / px - 1) - 2 * F
    for j in range(a, min(len(C), a + lim)):
        adv, fav = (L[j], H[j]) if sd > 0 else (H[j], L[j]); be = left < 1
        if (not close or be) and sd * (adv - s) <= 0: return got + left * pn(s if j == a else (min(O[j], s) if sd > 0 else max(O[j], s)))
        if close and not be and sd * (C[j] - s) < 0: return got + left * pn(C[j])
        if j > a:
            if t1 is not None and not be and sd * (fav - t1) >= 0:
                got += frac * pn(t1); left = 1 - frac; s = px
                if sd * (C[j] - px) < 0: return got + left * pn(C[j])
            if sd * (fav - tp) >= 0: return got + left * pn(max(O[j], tp) if sd > 0 else min(O[j], tp))
    return got + left * pn(C[j])
def job(a):
    D, q = a; O, H, L, C = (D[k].values for k in "ohlc"); up = C > pd.Series(C).rolling(200).mean().values; rng = np.random.default_rng(3); out = []
    for r in q.itertuples():
        j, sd, lim = int(r.j), int(r.sd), LIM[r.iv]; px = min(O[j], r.et) if sd > 0 else max(O[j], r.et); d = dict(tk=r.tk, sd=sd, d=r.d, day=r.day, idx=r.Index); w = np.arange(max(210, j - 1500), min(len(C) - lim - 2, j + 1500)); w = w[up[w] == (r.trend == (sd > 0))]; w = rng.choice(w, min(6, len(w)), replace=False) if len(w) else w
        R_ = abs(px - r.zb); T1 = {"그대로": None, "절반": px + (r.near - px) * .5, "2배": px + sd * 2 * R_, "1배": px + sd * R_}
        for n, t1 in T1.items():
            if t1 is not None and sd * (r.near - t1) <= 0: t1 = None
            for cl in (0, 1):
                nm = n + ("종" if cl else ""); d[nm] = wk(O, H, L, C, j, px, r.zb, r.near, t1, sd, lim, cl); z = [wk(O, H, L, C, e + 1, C[e], r.zb * C[e] / px, r.near * C[e] / px, None if t1 is None else t1 * C[e] / px, sd, lim, cl) for e in w]; d["r" + nm] = np.mean(z) if len(z) else np.nan
        out.append(d)
    return pd.DataFrame(out)
if __name__ == "__main__":
    from multiprocessing import Pool
    x = pd.read_pickle(f"{SP}/day/les.pkl"); x = x[(x.cap == 1) & x.touch]; X = pd.read_pickle(f"{SP}/day/bars5.pkl"); J = []
    for (t, iv), q in x.groupby(["tk", "iv"]): J.append((X[(t, iv)] if iv in ("5m", "60mx") else T3.rs(X[(t, "5m")], iv[:-1] + "min"), q))
    with Pool(4) as p: y = pd.concat(p.map(job, J, chunksize=1)).set_index("idx")
    y = y.join(x[["cnt", "trend", "strict", "fresh", "bosj", "iv", "sig"]]); y.to_pickle(f"{SP}/day/part.pkl"); y["bosj"] = y.bosj.astype(bool)
    for l, q in (("확정 모양", y[y.strict & (y.cnt >= 3) & y.trend]), ("확정 모양+강의 둘 다", y[y.strict & (y.cnt >= 3) & y.trend & y.fresh & y.bosj]), ("붙기만 포함, 지지저항+추세", y[(y.cnt >= 3) & y.trend]), ("넓게 전부", y)):
        print("==", l)
        for n in ("그대로", "절반", "2배", "1배"): print("   ", n, E.g(q.reset_index(drop=True), (n, n + "종")))
    q = y[(y.tk == "SOXL") & (y.sig == pd.Timestamp("2025-03-12 08:30", tz="America/New_York")) & (y.iv == "10m")]; print((q[["그대로", "그대로종", "절반", "절반종", "2배", "2배종"]] * 100).round(2).to_string())
