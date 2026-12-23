import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri5 as T3
T3.LIM["60mx"] = T3.LIM["60m"]; T3.LIM = {k: (v[0], 100000) for k, v in T3.LIM.items()}
A = pd.read_pickle(f"{SP}/day/bars5.pkl")[("SOXL", "5m")][list("ohlcv")]; N = pd.read_pickle(f"{SP}/day/bars_now.pkl")[("SOXL", "5m")][list("ohlcv")]; D = pd.concat([A[A.index < N.index[0]], N]); D = D[D.index >= "2026-08-01"]; px = D.c.iloc[-1]; print("지금", px, D.index[-1])
for iv, ru in (("5m", None), ("10m", "10min"), ("15m", "15min"), ("30m", "30min"), ("60mx", "h")):
    B = D if ru is None else T3.rs(D, ru)
    for sw in (True,):
        T3.SWEEP = sw; r = T3.run(B, iv, "SOXL", hi=1)
        if not len(r): continue
        for z in r.itertuples():
            c = B.c.values[z.i + 2:]; ext = (B.l.values[z.i + 2:] if z.sd > 0 else B.h.values[z.i + 2:])
            if len(c) and (z.sd * (c - z.zb) < 0).any(): continue                    # 이미 저점 이탈
            if abs(px / z.et - 1) > .2 or B.index[z.i] < pd.Timestamp("2026-11-20", tz="America/New_York"): continue
            tch = len(ext) and (z.sd * (ext - z.et) <= 0).any()
            print(iv, "정석" if sw else "저점깨기X", "롱" if z.sd > 0 else "숏", z.sig.strftime("%m/%d %H:%M"), f"오더블럭 {z.zb:.2f}~{z.zt:.2f} FVG {min(z.bot,z.top):.2f}~{max(z.bot,z.top):.2f} 지지저항 {z.lev:.2f}({z.cnt}) 크기 {z.size:.2f} 틈 {z.gap:.1f}", "추세O" if z.trend else "추세X", "이미 닿음" if tch else "안 닿음", f"거리 {(z.et/px-1)*100:+.1f}%")
