import sys, pandas as pd, numpy as np; SP = sys.argv[1]
f = lambda v: f"{len(v)}번 {(v>0).mean():.0%} {v.mean()*100:+.2f}" if len(v) else "0번"
for k in ("60m_1", "60mx_1", "60mx_99"):
    x = pd.read_pickle(f"{SP}/day/mtf2_{k}.pkl"); y = x[x.touch & x.A1.notna()]
    for l, q in (("다", y), ("지지저항", y[y.cnt >= 3]), ("속슬", y[y.tk == "SOXL"])): b = q.B5.notna(); print(k, l, "| 확인 나온 자리: 바로", f(q.A1[b]), "/ 5분 확인", f(q.B5[b]), "| 확인 안 나온 자리: 바로", f(q.A1[~b]))
x = pd.read_pickle(f"{SP}/day/mtf2_60mx_1.pkl"); y = x[x.touch & (x.tk == "SOXL")]; print(y[["sd", "sig", "d", "zb", "et", "bot", "top", "zt", "lev", "cnt", "three", "strict", "trend", "A1", "B5", "B1", "C5"]].assign(sig=lambda a: [t.strftime("%y-%m-%d %H:%M") for t in a.sig], d=lambda a: [t.strftime("%m-%d %H:%M") for t in a.d]).round(3).to_string())
