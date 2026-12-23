"""진짜 갭 빼기: 가운데 캔들(고~저)이 FVG 구간을 다 지나가야 캔들갭. cover = FVG 중 가운데 캔들이 덮은 비율. 날짜가 바뀌는 FVG도 제외"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri5 as T3, stp as S
def add(d, x, X):
    C = {}; cov, bod, nt = [], [], []
    for r in x.loc[d.index].itertuples():
        if (r.tk, r.iv) not in C: D = X[(r.tk, r.iv)] if r.iv in ("5m", "60mx") else T3.rs(X[(r.tk, "5m")], r.iv[:-1] + "min"); C[(r.tk, r.iv)] = (D.index, *(D[k].values for k in "ohlc"))
        I, O, H, L, K = C[(r.tk, r.iv)]; i = int(r.i); a, b = min(r.top, r.bot), max(r.top, r.bot); cov.append(max(0, min(H[i], b) - max(L[i], a)) / (b - a)); bod.append(max(0, min(max(O[i], K[i]), b) - max(min(O[i], K[i]), a)) / (b - a)); nt.append(I[i-1].date() != I[i+1].date())
    d["cover"], d["body"], d["n"] = cov, bod, nt; d["gap"] = (x.i - x.m).reindex(d.index).astype(int); d["real"] = d.n | (d.cover < .95); return d
def g(b, n):
    if not len(b): return "0번"
    v = b[n] * 100; w, s = v[v > 0], -v[v <= 0]; dd = (v - b["r" + n] * 100).groupby(b.day).mean(); return f"{len(v)}번 {(v>0).mean():.0%} {v.mean():+.2f} ({b['r'+n].mean()*100:+.2f}) 익{w.mean() if len(w) else 0:.1f}/손{s.mean() if len(s) else 0:.1f} 손익비 {w.mean()/s.mean() if len(w) and len(s) else np.nan:.2f} t{dd.mean()/dd.std()*len(dd)**.5 if len(dd) > 2 else np.nan:.1f} 상3빼 {v.sort_values()[:-3].mean():+.2f}"
if __name__ == "__main__":
    x = pd.read_pickle(f"{SP}/day/les.pkl"); X = pd.read_pickle(f"{SP}/day/bars5.pkl"); y = add(pd.read_pickle(f"{SP}/day/stp2.pkl"), x, X); z = S.nolap(add(pd.read_pickle(f"{SP}/day/tp2.pkl"), x, X)); N = "F봉절반아래"
    print("진짜 갭", int(y.real.sum()), "그중 날짜 바뀜", int(y.n.sum()), "장중인데 빈 갭", int((y.real & ~y.n).sum())); q = y[y.tk == "SOXL"].sort_values("d"); print([(n, round(c, 2), round(b, 2), bool(r), int(k)) for n, (c, b, r, k) in enumerate(zip(q.cover, q.body, q.real, q.gap), 1)])
    for l, a in (("전부", y), ("속슬", y[y.tk == "SOXL"]), ("속슬 빼고", y[y.tk != "SOXL"]), ("앞 1년", y[y.d < "2025-12-20"]), ("최근 1년", y[y.d >= "2025-12-20"])):
        for m, b in (("진짜 갭", a[a.real]), ("캔들갭", a[~a.real]), ("캔들갭+4봉", a[~a.real & (a.gap <= 4)]), ("몸통이 다 덮음", a[~a.real & (a.body >= .95)])): print(f"{l:6s} {m:10s}", g(b, N), "| 캔들끝", g(b, "F캔들끝")[:26])
    for l, a in (("붙기만 포함", z[z.trend & (z.cnt >= 3)]), ("넓게", z)):
        for m, b in (("진짜 갭", a[a.real]), ("캔들갭", a[~a.real]), ("캔들갭+4봉", a[~a.real & (a.gap <= 4)])): print(f"{l} {m}", "닿으면", g(b, "A2"), "| 캔들끝", g(b, "A2종")[:26])
