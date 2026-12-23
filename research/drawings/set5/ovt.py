import sys, numpy as np, pandas as pd
SP = sys.argv[1]; x = pd.concat([pd.read_pickle(f"{SP}/sf/ovpl_{k}.pkl") for k in ("IXIC", "GSPC", "DJI", "RUT", "SOX")])
for r in ("첫캔들/가까운 고점", "첫캔들/+5%"):
    y = x[x.rule == r].sort_values("d"); a = {}
    for kd, z in y.groupby("kind"): g = (z.d.diff().dt.days > 14).cumsum().values; c = z.pnl.groupby(g).mean() if False else z.groupby(g).pnl.mean(); a[kd] = c; print(r, kd, len(z), "묶어서", len(c), f"{c.mean()*100:+.1f}", "지수별", {k: (len(q), round(q.pnl.mean() * 100, 1)) for k, q in z.groupby("k")}, f"익 {z[z.pnl>0].pnl.mean()*100:+.1f} 손 {z[z.pnl<=0].pnl.mean()*100:+.1f}", "2000~12", round(z[z.d < "2013"].pnl.mean() * 100, 1))
    p, q = a["겹침"], a["FVG만"]; print("  차이 t", round((p.mean() - q.mean()) / np.sqrt(p.var() / len(p) + q.var() / len(q)), 2))
