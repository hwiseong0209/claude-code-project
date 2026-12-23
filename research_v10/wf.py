"""워크포워드: 2013년까지만 보고 기법을 고른 뒤, 2014~2026에서 확인"""
import sys, pickle, time, numpy as np
import combo100 as CB, lab
mode = sys.argv[1]; base = CB.BASE[mode]
PER = [("NDX", "2001-01-01", "2013-12-31", "Q01_13"), ("IXIC", "1986-01-01", "2013-12-31", "IX86_13"), ("IXIC", "1986-01-01", "1993-12-31", "IX86_93"),
       ("NDX", "2014-01-01", None, "Q14_26"), ("NDX", "2010-02-11", None, "QQQ10"), ("SPX", "1963-01-01", None, "SP63_26"), ("SPX", "1966-01-01", "1982-12-31", "SP66_82")]
def ev(add, names=("NDX", "IXIC")):
    mk = CB.mk_for(base, add); out = {}
    for nm in names:
        kw = dict(lab.PARAMS); kw.update(mk(nm, CB.M[nm]) or {})
        eq = lab.E.run(CB.M[nm], **kw)[0]
        for n2, a, b, lb in PER:
            if n2 == nm:
                c, d = lab.per(eq, a, b); out[lb] = (round(c, 1), round(d, 1))
    return out
def score(o, k, ref):
    if mode == "stable":
        if o["Q01_13"][0] < ref["Q01_13"][0] - 1.0: return -1e9
        return o["IX86_13"][0] + 0.5 * o["IX86_93"][0] + 0.25 * o["Q01_13"][0] + 0.25 * np.mean([o["IX86_13"][1], o["Q01_13"][1]]) - 0.15 * k
    return (o["Q01_13"][0] + o["IX86_13"][0]) / 2 - 0.15 * k
ref = ev([]); s0 = score(ref, 0, ref)
res = {n: score(ev([n]), 1, ref) - s0 for n in CB.NEW}
pool = [n for n, d in sorted(res.items(), key=lambda kv: -kv[1]) if d > 0.15]
print(mode, "2013년까지로 고른 후보", len(pool), flush=True)
cache = {}
def sc(k):
    if k not in cache: cache[k] = score(ev(list(k)), len(k), ref)
    return cache[k]
beam = [()]; best = ((), s0)
for depth in range(12):
    cand = {}
    for b in beam:
        for n in pool:
            if n in b: continue
            k = tuple(sorted(b + (n,)))
            if k not in cand: cand[k] = sc(k)
    top = sorted(cand.items(), key=lambda kv: -kv[1])[:8]
    if not top or top[0][1] <= best[1] + 0.05: break
    best = top[0]; beam = [k for k, _ in top]
key = list(best[0])
full_ref = ev([], ("NDX", "IXIC", "SPX")); full = ev(key, ("NDX", "IXIC", "SPX"))
print("고른 기법:", key)
print("기준(지금):", full_ref); print("추가 후   :", full)
pickle.dump(dict(add=key, ref=full_ref, out=full), open(f"{lab.D}/wf_{mode}.pkl", "wb"))
