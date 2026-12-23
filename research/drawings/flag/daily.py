import sys, os, numpy as np, pandas as pd; from multiprocessing import Pool; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/flag"); import flag as F
RK = None
def part(a):
    k, sd = a; D = pd.read_pickle(f"{SP}/all/d{k}.pkl"); rk = pd.read_pickle(f"{SP}/flag/rk{k}.pkl"); out = []
    for t, d in D.items():
        if t not in rk or len(d) < 300: continue
        r = rk[t].values[np.clip(np.searchsorted(rk.index.values, d.index.values, "right") - 1, 0, None)]; big = (r <= 100) & (d.index >= "2000")
        if not big.any(): continue
        w = np.flatnonzero(big); z = d.iloc[max(0, w[0] - 260):w[-1] + 90].astype(float); s = set(d.index[big]); out += [q for q in F.one((t, "15min", sd, z)) if q[5] in s]
    return out
if __name__ == "__main__":
    if not os.path.exists(f"{SP}/flag/rk0.pkl"):
        rk = pd.read_pickle(f"{SP}/all/rk.pkl"); U = pd.read_pickle(f"{SP}/all/uni.pkl")["T"].tolist()
        for k in range(4): c = [x for x in U[k::4] if x in rk]; c = [x for x in c if (rk[x] <= 100).any()]; rk[c].astype("float32").to_pickle(f"{SP}/flag/rk{k}.pkl")
    b = pd.read_parquet(f"{SP}/flag/SOXL_bn15.parquet")[list("ohlc")]
    for sd in (1, -1):
        B = pd.DataFrame(F.one(("SOXL", "15min", sd, b)), columns=F.COL)
        for (k, x), a in B.groupby(["k", "x"], sort=False): print("바이낸스 SOXL 15분", a.sd.iloc[0], k, x, F.g(a))
    with Pool(4) as p: A = pd.DataFrame(sum(p.map(part, [(k, sd) for sd in (1, -1) for k in range(4)], chunksize=1), []), columns=F.COL)
    A.to_pickle(f"{SP}/flag/daily.pkl"); sys.path.insert(0, f"{SP}/pf"); import relax as X; s = X.DEV["SPY"].c; up = (s > s.rolling(200).mean()); A["mu"] = up.reindex(A.d, method="ffill").values
    for (sd, k, x), a in A.groupby(["sd", "k", "x"], sort=False):
        y = a.groupby("d").r.mean(); print(f"일봉 {sd} {k:5s} {x:3s} {F.g(a)} t{y.mean()/(y.std()/np.sqrt(len(y))):+.1f}"); print("       시장 200일선 위", F.g(a[a.mu]), "| 아래", F.g(a[~a.mu])); print("       ", " | ".join(f"{u[:4]}~ {F.g(a[(a.d >= u) & (a.d < v)])}" for u, v in (("2000", "2013"), ("2013", "2024-12-22"), ("2024-12-22", "2030"))))
