import sys, pandas as pd
SP = sys.argv[1]; q = pd.read_pickle(f"{SP}/set3/sent.pkl")[4]; I = pd.read_pickle(f"{SP}/set3/idx.pkl")[q["t"]] * q["s"]; P = I.c.shift(1); A = I["2016-04-18":"2016-08-31"]; e = 1852.3
near = I.l[:"2016-04-17"].iloc[-10:].min(); print("진입 전 10일 저점", round(near))
for tp in (near, 1790):
    v, got, rest = 1.0, 0, 1.0; p = 1 - 3 * (e / P[A.index[0]] - 1)
    for d, r in A.iterrows():
        nt = lambda x: v * (1 - 3 * (x / P[d] - 1)) * .999 / (p * 1.001) - 1; s = e if rest < 1 else 1891
        if d > A.index[0]:
            if r.h >= s: x = max(r.o, s); got += rest * nt(x); print("나머지 정리", d.date(), round(x), f"{nt(x)*100:+.1f}%", "합계", f"{got*100:+.1f}%"); break
            if rest == 1 and r.l <= tp: x = min(r.o, tp); got += .7 * nt(x); rest = .3; print("70% 익절", d.date(), round(x), f"{nt(x)*100:+.1f}%")
        v *= 1 - 3 * (r.c / P[d] - 1)
