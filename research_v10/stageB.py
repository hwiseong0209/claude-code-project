import sys, pickle, time
import combo100 as CB
mode = sys.argv[1]
A = pickle.load(open(f"{CB.lab.D}/stageA_{mode}.pkl", "rb"))
ref, base = A["ref"], CB.BASE[mode]
pool = [n for n, (d, o) in sorted(A["res"].items(), key=lambda kv: -kv[1][0]) if d > 0.15]
print(mode, "후보", len(pool), flush=True)
cache = {}
def sc(key):
    if key not in cache:
        o = CB.ev(base, list(key))[0]; cache[key] = (CB.score(mode, o, len(key), ref), o)
    return cache[key][0]
beam = [()]; best = ((), sc(())); t = time.time()
for depth in range(12):
    cand = {}
    for b in beam:
        for n in pool:
            if n in b: continue
            k = tuple(sorted(b + (n,)))
            if k not in cand: cand[k] = sc(k)
    top = sorted(cand.items(), key=lambda kv: -kv[1])[:8]
    if not top or top[0][1] <= best[1] + 0.05:
        break
    best = top[0]; beam = [k for k, _ in top]
    print(f"깊이 {depth+1}: {best[1]:.2f} +{list(best[0])} ({time.time()-t:.0f}s)", flush=True)
key = list(best[0])
o, eqs = CB.ev(base, key, ("NDX", "IXIC", "SPX"))
print("\n최종 추가:", key); print({k: f"{v[0]}/{v[1]:.0f}" for k, v in o.items()})
pickle.dump(dict(add=key, out=o, eqs=eqs), open(f"{CB.lab.D}/stageB_{mode}.pkl", "wb"))
