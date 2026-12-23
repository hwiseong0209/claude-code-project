"""FVG가 밤사이 갭(전날 마감~프리장 시작)으로 생긴 것인가 vs 장중에 캔들로 만든 것인가"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri5 as T3, stp as S
x = pd.read_pickle(f"{SP}/day/les.pkl"); X = pd.read_pickle(f"{SP}/day/bars5.pkl"); y = pd.read_pickle(f"{SP}/day/stp2.pkl"); z = pd.read_pickle(f"{SP}/day/tp2.pkl"); C = {}
def idx(t, iv):
    if (t, iv) not in C: C[(t, iv)] = (X[(t, iv)] if iv in ("5m", "60mx") else T3.rs(X[(t, "5m")], iv[:-1] + "min")).index
    return C[(t, iv)]
def nt(r): I = idx(r.tk, r.iv); i = int(r.i); return I[i-1].date() != I[i+1].date()
def ob(r): I = idx(r.tk, r.iv); return I[int(r.k)].date() != I[int(r.i)].date()
q = x.loc[z.index.union(y.index)]; N = pd.Series([nt(r) for r in q.itertuples()], index=q.index); O = pd.Series([ob(r) for r in q.itertuples()], index=q.index)
def g(v, b): return f"{len(v)}번 {(v>0).mean():.0%} {v.mean()*100:+.2f} ({b.mean()*100:+.2f})" if len(v) else "0번"
y["n"], y["o"] = N.reindex(y.index), O.reindex(y.index)
for l, a in (("속슬", y[y.tk == "SOXL"]), ("속슬 빼고", y[y.tk != "SOXL"]), ("전부", y)):
    for m, b in (("밤사이 갭 FVG", a[a.n]), ("장중 FVG", a[~a.n]), ("  장중+오더블럭도 같은 날", a[~a.n & ~a.o]), ("  장중+오더블럭 전날", a[~a.n & a.o])): print(l, m, "| 봉절반", g(b["F봉절반아래"], b["rF봉절반아래"]), "| 캔들끝", g(b["F캔들끝"], b["rF캔들끝"]))
z["n"] = N.reindex(z.index); z["o"] = O.reindex(z.index); z = S.nolap(z)
for l, a in (("붙기만 포함(지지저항+추세)", z[z.trend & (z.cnt >= 3)]), ("넓게", z)):
    for m, b in (("밤사이 갭", a[a.n]), ("장중", a[~a.n]), ("  장중+같은 날", a[~a.n & ~a.o])): print(l, m, "| 닿으면", g(b["A2"], b["rA2"]), "| 캔들끝", g(b["A2종"], b["rA2종"]))
