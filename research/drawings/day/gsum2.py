import sys, numpy as np, pandas as pd
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import lab2 as Lb
X = {(iv, g): pd.read_pickle(f"{SP}/day/g_{iv}_{g}.pkl") for iv in ("5m", "15m", "60m") for g in ("s", "o")}
def g(y):
    y = Lb.nolap(y)
    if len(y) < 4: return f"{len(y)}번"
    s = f"{len(y)}번"
    for t in ("고점", "2배", "3배"):
        day = y.d.dt.date.values if hasattr(y.d, "dt") else np.array([a.date() for a in y.d]); c = (y[t] - y["r" + t]).groupby(day).mean(); s += f" | {t} {(y[t]>0).mean():.0%} {y[t].mean()*100:+.2f} ({y['r'+t].mean()*100:+.2f}) t{c.mean()/c.std()*len(c)**.5:.1f}" if len(c) > 3 else f" | {t} {(y[t]>0).mean():.0%} {y[t].mean()*100:+.2f}"
    return s
for iv in ("5m", "15m", "60m"):
    for sd, nm in ((1, "롱"), (-1, "숏")):
        for gr, gn in (("s", "속슬"), ("o", "다른7")):
            z = X[(iv, gr)]; z = z[(z.sd == sd) & (z.sz >= 1.5)]; print(f"== {iv} {nm} {gn} (가운데 몸통 1.5배↑)")
            for m in (0, 1, 1.5, 2): q = z[z.gap >= m]; print(f"   틈 {m}배↑ 전부 {g(q)}\n        +같은 색 {g(q[q.three])}\n        +같은 색+추세 {g(q[q.three & q.trend])}\n        +지지저항+같은 색+추세 {g(q[(q.ov | q.bk) & q.three & q.trend])}")
z = pd.concat([X[("5m", "s")], X[("15m", "s")].assign(tk="SOXL15")]); z = z[(z.sz >= 1.5) & (z.gap >= 1.5) & z.three]; z = Lb.nolap(z); print(z.sort_values("d")[["tk", "sd", "d", "gap", "sz", "ov", "bk", "trend", "R", "고점", "3배"]].round(3).to_string())
