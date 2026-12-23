import sys, pickle, itertools
from multiprocessing import Pool
import numpy as np, pandas as pd
import sim
X = sim.X
def st(e, a, b=None):
    e = e[e.index >= pd.Timestamp(a)]
    if b: e = e[e.index <= pd.Timestamp(b)]
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1) * 100, (e / e.cummax() - 1).min() * 100
def met(df):
    e = df["eq"]
    a = st(e, "2010-02-12", "2017-12-31"); b = st(e, "2018-01-01"); c = st(e, "2010-02-12"); d = st(e, "2022-01-01")
    return dict(c_a=a[0], m_a=a[1], c_b=b[0], m_b=b[1], c_all=c[0], m_all=c[1], c_22=d[0])
RULES = []
for sym in ("QID", "TQQQ", "both"):
    for basis in ("day", "cost"):
        for rb in (True, False):
            for x in range(1, 11):
                for p in (0.25, 0.5, 0.75, 1.0):
                    RULES.append((sym, basis, rb, f"단일 {x}% {int(p*100)}%", [(x / 100, p)]))
            for x in range(1, 6):
                RULES.append((sym, basis, rb, f"분할3 {x}/{2*x}% 1/3씩(1/3 남김)", [(x / 100, 1/3), (2 * x / 100, 1/3)]))
                RULES.append((sym, basis, rb, f"분할4 {x}/{2*x}/{3*x}% 1/4씩(1/4 남김)", [(x / 100, .25), (2 * x / 100, .25), (3 * x / 100, .25)]))
                RULES.append((sym, basis, rb, f"분할2 {x}/{2*x}% 1/4·1/4(절반 남김)", [(x / 100, .25), (2 * x / 100, .25)]))
def one(r):
    sym, basis, rb, name, lad = r
    df, ev = sim.run(dict(sym=sym, ladder=lad, basis=basis), rebuild=rb)
    m = met(df); m.update(sym=sym, basis=basis, rebuild=rb, name=name, n_q=int((ev.sym == "QID").sum()) if len(ev) else 0,
                          n_t=int((ev.sym == "TQQQ").sum()) if len(ev) else 0)
    return m
if __name__ == "__main__":
    base, _ = sim.run(None); B = met(base); print("기준", {k: round(v, 2) for k, v in B.items()}, flush=True)
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as P:
        res = []
        for i, m in enumerate(P.imap_unordered(one, RULES, chunksize=2)):
            res.append(m)
            if i % 50 == 0: print(i, len(RULES), flush=True)
    R = pd.DataFrame(res)
    for k in ("c_a", "c_b", "c_all", "c_22"): R["d" + k[1:]] = R[k] - B[k]
    for k in ("m_a", "m_b", "m_all"): R["d" + k] = R[k] - B[k]
    R.to_pickle("grid.pkl"); pickle.dump(B, open("base.pkl", "wb"))
    print("rules", len(R), "both-period positive", int(((R.d_a > 0) & (R.d_b > 0)).sum()))
