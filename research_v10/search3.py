import sys, pickle, time, numpy as np
import comp, lab
from robust import shift_parts
COMPS, M = comp.COMPS, comp.M
mode, Q10, Q01, TAG = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
PEN = 0.25; WID = 8
CAL = {"bull_tom", "fomc", "bull_hallo"}
def is_ext(i):
    n = COMPS[i][1]; return any(k in n for k in ("금리", "역전", "VIX", "국채")) or COMPS[i][0] == "eq"
def mk_for(idxs):
    def mk(nm, m):
        parts = []
        for i in idxs:
            p = COMPS[i][2](nm)
            parts.append(p if (COMPS[i][0] in CAL or is_ext(i)) else shift_parts(p, 1))
        return comp.merge(parts)
    return mk
cache = {}
def ev(key):
    if key not in cache:
        cache[key] = lab.evaluate(mk_for(list(key)), M, ("NDX", "IXIC"))[0]
    return cache[key]
def score(o, k):
    q10, q01 = o["QQQ10"][0], o["QQQ01"][0]
    if mode == "stable":
        if q10 < Q10 or q01 < Q01: return -1e9
        mdd = np.mean([o["IX86-26"][1], o["QQQ01"][1], o["QQQ10"][1]])
        return o["IX86-26"][0] + 0.5 * o["IX86-93"][0] + 0.25 * (q10 + q01) / 2 + 0.25 * mdd - PEN * k
    return (q10 + q01 + o["IX86-26"][0]) / 3 - PEN * k
beam = [()]; best = ((), score(ev(()), 0)); t0 = time.time()
for depth in range(14):
    cand = {}
    for b in beam:
        used = {COMPS[i][0] for i in b}
        for i, (g, n, f) in enumerate(COMPS):
            if g in used: continue
            key = tuple(sorted(b + (i,)))
            if key not in cand: cand[key] = score(ev(key), len(key))
    top = sorted(cand.items(), key=lambda kv: -kv[1])[:WID]
    if not top or top[0][1] <= best[1] + 0.05:
        if top and top[0][1] > best[1]: best = top[0]
        break
    best = max(best, top[0], key=lambda kv: kv[1]); beam = [k for k, _ in top]
    print(f"깊이 {depth+1}: {top[0][1]:.2f}", [COMPS[i][1] for i in top[0][0]], f"({time.time()-t0:.0f}s)", flush=True)
key = best[0]
o, eqs = lab.evaluate(mk_for(list(key)), M)
print("\n최종:", [COMPS[i][1] for i in key]); print({k: f"{v[0]}/{v[1]:.0f}" for k, v in o.items()})
pickle.dump(dict(key=key, out=o), open(f"{lab.D}/search_{TAG}.pkl", "wb"))
