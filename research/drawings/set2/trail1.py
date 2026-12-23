import sys, pandas as pd
SP = sys.argv[1]; q = pd.read_pickle(f"{SP}/set2/sent.pkl")[1]; D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["1995-01-01":] * q["s"]; A = D["2008-07-14":"2008-12-31"]; P = D.c.shift(1); c0 = D.c["2008-07-11"]
for X in (.02, .03, .05, .07):
    v, pk = 1.0, c0
    for d, r in A.iterrows():
        S = pk * (1 - X)
        if r.l <= S: px = min(r.o, S); print(f"-{X:.0%}", d.date(), round(px), f"{((v * (1 + 3 * (px / P[d] - 1))) * .999 / 1.001 - 1) * 100:+.1f}%"); break
        v *= 1 + 3 * (r.c / P[d] - 1); pk = max(pk, r.h)
