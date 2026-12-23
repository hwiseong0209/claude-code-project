import sys, numpy as np, pandas as pd
x = pd.read_pickle(f"{sys.argv[1]}/day/ob.pkl"); x["day"] = [a.date() for a in x.d]; x["ob"] = x.obA | x.obB
def nolap(y, t):
    o = []
    for g, z in y.sort_values("j").groupby(["tk", "iv", "sd"]):
        last = -1
        for ix, j, e in zip(z.index, z.j, z["e" + t]):
            if j > last: o.append(ix); last = e
    return y.loc[o]
def f(y, T):
    s = []
    for t in T:
        q = nolap(y, t)
        if len(q) < 4: s.append(f"{len(q)}번"); continue
        c = (q[t] - q["r" + t]).groupby(q.day).mean(); w = q[q[t] > 0][t].mean() * 100; ls = q[q[t] <= 0][t].mean() * 100; s.append(f"{t} {len(q)}번 {(q[t]>0).mean():.0%} {q[t].mean()*100:+.2f} ({q['r'+t].mean()*100:+.2f}) 익{w:+.1f}손{ls:+.1f} t{c.mean()/c.std()*len(c)**.5:.1f}")
    return " | ".join(s)
T = ("한번고점", "한번2배", "나눠2배", "한번3배")
for iv in ("5m", "15m", "60m"):
    for sd, nm in ((1, "롱"), (-1, "숏")):
        for gn, z in (("속슬", x[(x.tk == "SOXL")]), ("나머지19", x[x.tk != "SOXL"])):
            z = z[(z.iv == iv) & (z.sd == sd) & (z.gap >= 1)]; b = z[z.three]; bt = b[b.trend]; print(f"== {iv} {nm} {gn} 틈1배↑ 몸통1.5배↑"); print("  조건없음      ", f(z, T)); print("  같은색        ", f(b, T)); print("  +추세         ", f(bt, T)); print("  +추세+오더블럭(바로앞)", f(bt[bt.obA], T)); print("  +추세+오더블럭(예전것)", f(bt[bt.obB], T)); print("  +추세+오더블럭 없음 ", f(bt[~bt.ob], T)); q = bt[bt.ov | bt.bk]; print("  +추세+지지저항+오더블럭", f(q[q.ob], T)); print("  +추세+지지저항+예전OB", f(q[q.obB], T))
