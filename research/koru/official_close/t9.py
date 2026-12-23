"""새 자료 확인: EWY 1분봉(미국 애프터) x3, 지난 겨울 두 번 + 2026-03 하순 EWY 선물."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/fix/t5.py").read().split("days = [")[0])
Q = pd.read_pickle(f"{SP}/koru/EWY_pol1m.pkl")[["o", "h", "l", "c"]]; rows = []; skip = 0
def dayf(x):
    w = Q[T(x, "09:00"):T(x, "09:59")]; n = len(w)
    if n < 8 or w.index[0] > T(x, "09:02"): return None, n
    f = w.reindex(pd.date_range(T(x, "09:00"), T(x, "09:59"), freq="1min")); f["c"] = f.c.ffill(); f["c"] = f.c.fillna(f.o.bfill())
    for k in "ohl": f[k] = f[k].fillna(f.c)
    return (f / f.o.iloc[0] - 1) * 3 + 1, n
for x in G.index:
    a, b, c_, e_ = (pd.Timestamp(z).date() for z in ("2024-12-24", "2025-03-07", "2025-11-03", "2026-03-06"))
    if (a <= x <= b) or (c_ <= x <= e_): w, n = dayf(x)
    elif pd.Timestamp("2026-03-17").date() <= x <= pd.Timestamp("2026-03-31").date(): w, n = day(x, E, 3), 60
    else: continue
    if w is None: skip += 1; continue
    r = dict(d=x, n=n, lo=min(G.삼[x], G.닉[x]), hi=max(G.삼[x], G.닉[x]), k2=px(w, x, "09:02") / px(w, x, "09:00") - 1)
    for e in ("09:14", "09:29", "09:59"):
        for tp, sl in ((.03, .015), (.03, .02), (.03, .03), (.01, .015), (.02, .015)): r[f"{tp}_{sl}_{e}"] = ex(w, x, "09:02", tp, sl, end=e)
    rows.append(r)
N = pd.DataFrame(rows); N.to_pickle(f"{SP}/koru/fix/R9.pkl"); print("새 자료", len(N), "일, 거래 드물어 뺀 날", skip, "| 9시대 분봉 수 중간값", N.n.median(), N.d.iloc[0], N.d.iloc[-1])
O = pd.read_pickle(f"{SP}/koru/fix/R8.pkl"); C = {"아무 날": lambda R: R.lo > -9, "둘 다 0~2% 출발": lambda R: (R.lo > 0) & (R.lo < .02), "둘 다 +2%↑": lambda R: R.lo >= .02, "둘 다 플러스+코루 따라": lambda R: (R.lo > 0) & (R.k2 >= .002), "둘 다 -1%↓+코루↓": lambda R: (R.hi <= -.01) & (R.k2 <= -.002)}
y1 = N.d < pd.Timestamp("2025-06-01").date()
for n, f in C.items():
    c = f(N); print("==", n, int(c.sum()), "일"); print("   익3: " + " | ".join(f"{e[:2]}:{int(e[3:])+1:02d} 손{s*100:g} {g(N[c][f'0.03_{s}_{e}'])}" for e in ("09:29", "09:59") for s in (.015, .02, .03))); print("   익1손1.5 9:15", g(N[c]["0.01_0.015_09:14"]), "| 겨울1", g(N[c & y1]["0.03_0.02_09:59"]), "겨울2+3월", g(N[c & ~y1]["0.03_0.02_09:59"]))
    if n in ("둘 다 0~2% 출발", "아무 날"):
        for s, e in ((.02, "09:29"), (.02, "09:59")): z = pd.concat([N[c][f"0.03_{s}_{e}"], O[f(O)][f"{s}_{e}_09:02"]]).dropna(); print(f"   합친 것 손{s*100:g} {e}", g(z), "t", round(z.mean() / z.std() * len(z) ** .5, 2), "이길 때", f"{z[z>0].mean():+.1%}", "질 때", f"{z[z<=0].mean():+.1%}")
