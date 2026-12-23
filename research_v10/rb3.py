import sys, pickle, numpy as np, pandas as pd
import comp, lab
from robust import shift_parts, episodes, fmt
COMPS, M = comp.COMPS, comp.M
CAL = {"bull_tom", "fomc", "bull_hallo"}
def is_ext(i):
    n = COMPS[i][1]; return any(k in n for k in ("금리", "역전", "VIX", "국채")) or COMPS[i][0] == "eq"
def mk_for(idxs):
    def mk(nm, m):
        return comp.merge([(COMPS[i][2](nm) if (COMPS[i][0] in CAL or is_ext(i)) else shift_parts(COMPS[i][2](nm), 1)) for i in idxs])
    return mk
def run(idxs, names=("NDX", "IXIC", "SPX")):
    return lab.evaluate(mk_for(list(idxs)), M, names)
if __name__ == "__main__":
    tag = sys.argv[1]
    key = list(pickle.load(open(f"{lab.D}/search_{tag}.pkl", "rb"))["key"])
    o, eqs = run(key)
    print(f"### {tag}\n구성:", [COMPS[i][1] for i in key]); print("결과:", fmt(o)); print("위기:", episodes(eqs))
    print("빼기:")
    for i in key:
        oo, _ = run([j for j in key if j != i]); print(f"  -{COMPS[i][1]:26s}", fmt(oo))
    print("이웃 값으로 바꾸기:")
    for i in key:
        g = COMPS[i][0]
        for j, c in enumerate(COMPS):
            if c[0] == g and j != i:
                oo, _ = run([j if k == i else k for k in key]); print(f"  {COMPS[i][1]} → {c[1]:22s}", fmt(oo))
    pickle.dump(eqs, open(f"{lab.D}/eqs_{tag}.pkl", "wb"))
