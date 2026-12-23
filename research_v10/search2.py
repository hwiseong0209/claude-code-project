import sys, pickle, time, numpy as np
import comp
COMPS = comp.COMPS
mode = sys.argv[1]          # stable / aggr
Q10 = float(sys.argv[2]) if len(sys.argv) > 2 else 41.6
Q01 = float(sys.argv[3]) if len(sys.argv) > 3 else 36.4
TAG = sys.argv[4] if len(sys.argv) > 4 else mode
WID = 8
cache = {}
def ev(key):
    if key not in cache:
        cache[key] = comp.run_combo(list(key), ("NDX", "IXIC"))[0]
    return cache[key]
def score(o):
    q10, q01 = o["QQQ10"][0], o["QQQ01"][0]
    if mode == "stable":
        if q10 < Q10 or q01 < Q01:
            return -1e9
        mdd = np.mean([o["IX86-26"][1], o["QQQ01"][1], o["QQQ10"][1]])
        return o["IX86-26"][0] + 0.5 * o["IX86-93"][0] + 0.25 * (q10 + q01) / 2 + 0.25 * mdd
    return (q10 + q01 + o["IX86-26"][0]) / 3
beam = [()]
best = ((), score(ev(())))
t0 = time.time()
for depth in range(14):
    cand = {}
    for b in beam:
        used = {COMPS[i][0] for i in b}
        for i, (g, n, f) in enumerate(COMPS):
            if g in used: continue
            key = tuple(sorted(b + (i,)))
            if key in cand: continue
            cand[key] = score(ev(key))
    top = sorted(cand.items(), key=lambda kv: -kv[1])[:WID]
    if not top or top[0][1] <= best[1] + 0.05:
        if top and top[0][1] > best[1]: best = top[0]
        break
    best = max(best, top[0], key=lambda kv: kv[1])
    beam = [k for k, _ in top]
    print(f"깊이 {depth+1}: 최고 {top[0][1]:.2f} ", [COMPS[i][1] for i in top[0][0]], f"({time.time()-t0:.0f}s, {len(cache)} evals)", flush=True)
key = best[0]
print("\n최종:", [COMPS[i][1] for i in key])
o, _ = comp.run_combo(list(key))
print({k: f"{v[0]}/{v[1]:.0f}" for k, v in o.items()})
pickle.dump(dict(key=key, out=o, cache=cache), open(f"/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/macro/search_{TAG}.pkl", "wb"))
