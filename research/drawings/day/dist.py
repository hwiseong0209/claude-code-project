import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri5 as T3, stp as S
x = pd.read_pickle(f"{SP}/day/les.pkl"); X = pd.read_pickle(f"{SP}/day/bars5.pkl"); y = pd.read_pickle(f"{SP}/day/stp2.pkl"); z = pd.read_pickle(f"{SP}/day/tp2.pkl"); C = {}
def idx(t, iv):
    if (t, iv) not in C: C[(t, iv)] = (X[(t, iv)] if iv in ("5m", "60mx") else T3.rs(X[(t, "5m")], iv[:-1] + "min")).index
    return C[(t, iv)]
def g(b, n): v = b[n] * 100; w, s = v[v > 0], -v[v <= 0]; return f"{len(v)}번 {(v>0).mean():.0%} {v.mean():+.2f} ({b['r'+n].mean()*100:+.2f}) 손익비 {w.mean()/s.mean() if len(w) and len(s) else np.nan:.2f} 상3빼 {v.sort_values()[:-3].mean():+.2f}" if len(v) else "0번"
for d in (y, z): d["gap"] = (x.i - x.m).reindex(d.index).astype(int); d["n"] = [idx(r.tk, r.iv)[int(r.i)-1].date() != idx(r.tk, r.iv)[int(r.i)+1].date() for r in x.loc[d.index].itertuples()]
print("간격 분포", y.gap.describe().round(1).to_dict())
q = y[y.tk == "SOXL"].sort_values("d"); print("속슬 10개 간격", [(n, int(a), f"{v*100:+.1f}", "갭" if c else "") for n, (a, v, c) in enumerate(zip(q.gap, q["F봉절반아래"], q.n), 1)])
for l, a in (("속슬", y[y.tk == "SOXL"]), ("속슬 빼고", y[y.tk != "SOXL"]), ("전부", y), ("최근 1년", y[y.d >= "2025-12-20"]), ("앞 1년", y[y.d < "2025-12-20"])):
    for m, b in (("4봉 이내", a[a.gap <= 4]), ("5봉 이상", a[a.gap >= 5])): print(l, m, "| 봉절반", g(b, "F봉절반아래"), "| 캔들끝", g(b, "F캔들끝"))
for k in (1, 2, 3, 4, 5, 6, 8, 10, 15, 99): print("이내", k, g(y[y.gap <= k], "F봉절반아래"), "| 갭 빼고", g(y[(y.gap <= k) & ~y.n], "F봉절반아래"))
z = S.nolap(z)
for l, a in (("붙기만 포함", z[z.trend & (z.cnt >= 3)]), ("넓게", z)):
    for m, b in (("4봉 이내", a[a.gap <= 4]), ("5봉 이상", a[a.gap >= 5])): print(l, m, "| 닿으면", g(b, "A2"), "| 캔들끝", g(b, "A2종"))
print(y[y.gap <= 4].groupby("tk")["F봉절반아래"].agg(["size", lambda v: (v > 0).mean(), "mean"]).round(4).to_string())
