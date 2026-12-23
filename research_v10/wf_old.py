"""이전 라운드(79개 기법, v9 위에) 선택 과정도 2013년까지로만 해서 2014~2026 확인"""
import sys, pickle, numpy as np
import comp, lab, rb3
COMPS, M = comp.COMPS, comp.M
mode = sys.argv[1]
PER = [("NDX", "2001-01-01", "2013-12-31", "Q01_13"), ("IXIC", "1986-01-01", "2013-12-31", "IX86_13"), ("IXIC", "1986-01-01", "1993-12-31", "IX86_93"),
       ("NDX", "2014-01-01", None, "Q14_26"), ("NDX", "2010-02-11", None, "QQQ10"), ("SPX", "1963-01-01", None, "SP63_26"), ("SPX", "1966-01-01", "1982-12-31", "SP66_82")]
def ev(idxs, names=("NDX", "IXIC")):
    mk = rb3.mk_for(list(idxs)); out = {}
    for nm in names:
        kw = dict(lab.PARAMS); kw.update(mk(nm, M[nm]) or {})
        eq = lab.E.run(M[nm], **kw)[0]
        for n2, a, b, lb in PER:
            if n2 == nm:
                c, d = lab.per(eq, a, b); out[lb] = (round(c, 1), round(d, 1))
    return out
ref = ev(())
def score(o, k):
    if mode == "stable":
        if o["Q01_13"][0] < ref["Q01_13"][0]: return -1e9
        return o["IX86_13"][0] + 0.5 * o["IX86_93"][0] + 0.25 * o["Q01_13"][0] + 0.25 * np.mean([o["IX86_13"][1], o["Q01_13"][1]]) - 0.25 * k
    return (o["Q01_13"][0] + o["IX86_13"][0]) / 2 - 0.25 * k
cache = {}
def sc(k):
    if k not in cache: cache[k] = score(ev(k), len(k))
    return cache[k]
beam = [()]; best = ((), sc(()))
for depth in range(14):
    cand = {}
    for b in beam:
        used = {COMPS[i][0] for i in b}
        for i, c in enumerate(COMPS):
            if c[0] in used: continue
            k = tuple(sorted(b + (i,)))
            if k not in cand: cand[k] = sc(k)
    top = sorted(cand.items(), key=lambda kv: -kv[1])[:8]
    if not top or top[0][1] <= best[1] + 0.05: break
    best = top[0]; beam = [k for k, _ in top]
key = list(best[0])
print(mode, "2013년까지로 고른 기법:", [COMPS[i][1] for i in key])
print("v9      :", ev((), ("NDX", "IXIC", "SPX")))
print("선택 후 :", ev(key, ("NDX", "IXIC", "SPX")))
