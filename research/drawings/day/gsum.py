import sys, numpy as np, pandas as pd
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import lab2 as Lb
def g(y, T=("고점", "3배")):
    y = Lb.nolap(y); return f"{len(y)}번" if len(y) < 4 else f"{len(y)}번 " + " / ".join(f"{t} {(y[t]>0).mean():.0%} {y[t].mean()*100:+.2f}({y['r'+t].mean()*100:+.2f})" for t in T)
for grp, gn in (("s", "속슬"), ("o", "다른7")):
    for iv in ("2m", "5m", "15m", "60m"):
        try: x = pd.read_pickle(f"{SP}/day/g_{iv}_{grp}.pkl")
        except FileNotFoundError: continue
        for sd, nm in ((1, "롱"), (-1, "숏")):
            z = x[x.sd == sd]; s = z.ov | z.bk; print(f"== {gn} {iv} {nm}")
            for a, b in ((0, .5), (.5, 1), (1, 2), (2, 99)): q = z[(z.gap >= a) & (z.gap < b)]; print(f"  틈 {a}~{b}배: 전부 {g(q)} | 3색 {g(q[q.three])} | 지지저항+3색+추세 {g(q[(q.ov | q.bk) & q.three & q.trend])}")
            q = z[z.gap >= 1]; print(f"  틈 1배↑: 지지저항 {g(q[q.ov | q.bk])} | 돌파 {g(q[q.bk])} | 돌파+3색 {g(q[q.bk & q.three])} | 추세 {g(q[q.trend])} | 추세+3색 {g(q[q.trend & q.three])}")
D = pd.read_pickle(f"{SP}/day/bars.pkl")[("SOXL", "5m")]; F = [q for q in Lb.find(D, 1) if q[9] >= 2]; print("속슬 5분 틈 2배 이상", len(F)); i = D.index.get_loc(pd.Timestamp("2026-12-21 16:00", tz="America/New_York")); print([(str(D.index[q[0]])[5:16], round(q[2], 2), round(q[1], 2), f"틈 {q[9]:.1f}배 몸통 {q[8]:.1f}배", q[4], q[5], q[7]) for q in F[-12:]])
