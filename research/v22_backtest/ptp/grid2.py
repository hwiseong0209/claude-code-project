import pickle, numpy as np, pandas as pd
from multiprocessing import Pool
import sim
from grid import met
B = pickle.load(open("base.pkl", "rb"))
JOBS = []
for prob, p, rb in ((0.065, 0.5, False), (0.04, 1.0, False), (0.10, 0.25, True), (0.065, 0.5, True)):
    for seed in range(40):
        JOBS.append(("placebo", dict(sym="QID", mode="placebo", prob=prob, p=p, seed=seed), rb, f"무작위 {prob} {p} rb{rb}"))
for sym in ("QID", "TQQQ", "both"):
    for X in (0.0, 0.01, 0.02, 0.03, 0.05):
        for p in (0.5, 1.0):
            for rb in (True, False):
                JOBS.append(("grid", dict(sym=sym, mode="grid", X=X, p=p), rb, f"격자따라 {sym} {int(X*100)}% {p} rb{rb}"))
def one(j):
    kind, rule, rb, name = j
    rule = dict(rule)
    if kind == "placebo": rule["rng"] = np.random.default_rng(rule["seed"])
    df, ev = sim.run(rule, rebuild=rb)
    m = met(df); m.update(kind=kind, name=name, n_q=int((ev.sym == "QID").sum()) if len(ev) else 0, n_t=int((ev.sym == "TQQQ").sum()) if len(ev) else 0)
    return m
if __name__ == "__main__":
    with Pool(4) as P: res = P.map(one, JOBS, chunksize=2)
    R = pd.DataFrame(res)
    for k in ("c_a", "c_b", "c_all", "c_22"): R["d" + k[1:]] = R[k] - B[k]
    R["dm_all"] = R.m_all - B["m_all"]
    R.to_pickle("grid2.pkl")
    pd.set_option("display.width", 250)
    P_ = R[R.kind == "placebo"]
    print(P_.groupby("name")[["n_q", "d_a", "d_b", "d_all"]].describe(percentiles=[.1, .5, .9]).round(2).T.to_string())
    print(R[R.kind == "grid"][["name", "n_q", "n_t", "d_a", "d_b", "d_all", "d_22", "dm_all"]].round(2).to_string())
