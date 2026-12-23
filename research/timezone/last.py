import sys, numpy as np, pandas as pd; from search import *
from concurrent.futures import ThreadPoolExecutor
T = "QQQ SPY IWM DIA XLK XLF XLE XLV XLI XLY XLP XLU XBI KRE GDX TLT GLD EEM EWJ EWZ FXI EWY EWT NVDA AMD MU INTC AMAT TXN AAPL MSFT AMZN GOOGL".split()
def one(t):
    x = get(t, N); x = x[x.index >= "2000-01-01"]; c, o, h, l = (x[k] for k in ("close", "open", "high", "low")); gp = o / c.shift(1) - 1; cl = (c - l) / (h - l); ct = int(np.searchsorted(x.index, d[cut])); up = (c > c.rolling(5).mean()).values; n_ = len(c); J = np.full(n_, n_ - 1); nx = n_ - 1
    for i in range(n_ - 1, -1, -1): J[i] = nx; nx = i if up[i] else nx
    r_ = pd.Series(c.values[J] / c.values - 1, x.index); L = cl <= cl.iloc[:ct].quantile(.2); Gp = gp >= gp.iloc[:ct].quantile(.8); ok = J < n_ - 1; z = pd.DataFrame({"r": r_, "g": Gp, "L": L, "p": np.arange(n_) >= ct})[ok].iloc[250:]; return t, z[z.L]
with ThreadPoolExecutor(8) as e: Y = list(e.map(one, T))
print("저가 마감한 날 중: 높게 열린 날 vs 아닌 날 (1배, 33종목, 겹침 포함)")
for p, nm in ((False, "앞"), (True, "뒤")):
    A = pd.concat([z[z.p == p].assign(t=t) for t, z in Y]); a, b = A[A.g], A[~A.g]; D_ = [(z[(z.p == p) & z.g].r.mean() - z[(z.p == p) & ~z.g].r.mean()) for _, z in Y]; print("  ", nm, f"높게 열림 {len(a)}번 {a.r.mean():+.2%} | 아님 {len(b)}번 {b.r.mean():+.2%} | 더 나은 종목 {sum(q > 0 for q in D_)}/{len(D_)}")
kg = [i for i, z in enumerate(names) if z[1] == "오늘 갭 상위20%"][0]; kc = [i for i, z in enumerate(names) if z[1] == "종가 위치 하위20%"][0]; J, x = XR[1][0]; h = M[kg] & M[kc]; print("속슬: 저가 마감인데 높게 안 열린 날", "앞", f(run(M[kc] & ~M[kg], J, x, st, cut)), "| 뒤", f(run(M[kc] & ~M[kg], J, x, cut, n)))
S = pd.read_pickle(f"{sys.argv[2]}/sig/J.pkl"); S = S[(S.index.hour * 60 + S.index.minute >= 570) & (S.index.hour < 20)]; gq = np.nanquantile(F["오늘 갭"].values[tr], .8); cq = np.nanquantile(F["종가 위치"].values[tr], .2)
P = {k.date(): z for k, z in S.groupby(S.index.normalize())}; ds = [k for k in sorted(P) if k in set(t.date() for t in d)]; O = []
at = lambda z, hm: z.c[z.index.hour * 60 + z.index.minute < hm].iloc[-1]
C16 = {k: at(P[k], 960) for k in ds}; di = {t.date(): i for i, t in enumerate(d)}
for a, b in zip(ds, ds[1:]):
    z = P[b]; day = z[z.index.hour < 16]; o = day.o.iloc[0]; i = di[b]
    for hm in (950, 955): q = day[day.index.hour * 60 + day.index.minute < hm]; px = q.c.iloc[-1]; O.append((b, hm, bool((o / C16[a] - 1 >= 3 * gq) & ((px - q.l.min()) / (q.h.max() - q.l.min()) <= cq)), bool(h[i]), i, px, C16[b], at(z, 975) if len(z) else np.nan))
W = pd.DataFrame(O, columns="d hm early real i px c16 c1615".split()); 
for hm in (950, 955):
    w = W[W.hm == hm]; print(f"{hm // 60}:{hm % 60:02d} 판단 vs 마감 신호: 둘 다 {(w.early & w.real).sum()} 미리만 {(w.early & ~w.real).sum()} 마감만 {(~w.early & w.real).sum()}")
    for nm, col in (("그때 바로 매수", "px"),): q = w[w.early]; q = q[[J[i] < n - 1 for i in q.i]]; r_ = np.array([C16.get(d[J[i]].date(), np.nan) / v - 1 - .002 for i, v in zip(q.i, q[col])]); r_ = r_[~np.isnan(r_)]; print("    미리 판단해 바로 매수", f(r_))
q = W[(W.hm == 955) & W.real]; q = q[[J[i] < n - 1 for i in q.i]]
for nm, col in (("종가", "c16"), ("16:15 애프터", "c1615")): r_ = np.array([C16.get(d[J[i]].date(), np.nan) / v - 1 - .002 for i, v in zip(q.i, q[col])]); r_ = r_[~np.isnan(r_)]; print("   마감 뒤 확정 신호,", nm, "매수", f(r_))
print("최근 신호", [(d[i].date(), f"{x[i]:+.1%}") for i in np.flatnonzero(h[cut:])[-6:] + cut], "오늘 상태", h[-1], d[-1].date())
