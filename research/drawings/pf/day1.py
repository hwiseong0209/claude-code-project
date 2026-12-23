import sys, time, numpy as np, pandas as pd; from multiprocessing import Pool; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/pf"); import eng
E = pd.read_pickle(f"{SP}/pf/dev.pkl"); E.pop("VIX", None); PER = [("2000", "2013"), ("2013", "2024-12-22"), ("2024-12-22", "2030")]
def one(a):
    t, sd = a; D = E[t]; D = eng.flip(D) if sd == "숏" else D; nm, M, atr, m5 = eng.feats(D); X = eng.outcomes(D, atr, m5, .002 / 3); d = D.index; return sd, nm, np.stack([eng.stat(M[:, (d >= p) & (d < q)], X[:, (d >= p) & (d < q)]) for p, q in PER])
if __name__ == "__main__":
    t0 = time.time(); R = {}
    with Pool(4) as p:
        for sd, nm, s in p.imap_unordered(one, [(t, s) for t in E for s in ("롱", "숏")]): R[sd] = R.get(sd, 0) + s
    pd.to_pickle((nm, eng.CFG, R), f"{SP}/pf/day1.pkl"); print("초", round(time.time() - t0), "조합", len(nm) * len(eng.CFG) * 2)
