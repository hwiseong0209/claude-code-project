"""따로 짠 단순 계산으로 거래 결과를 다시 구해 맞춰봄"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.argv = ["", SP]; sys.path.insert(0, f"{SP}/day"); import ict as T, pipe as P
y = T.trades("SOXX"); D = P.frames("SOXX", "A", T.BARS)[0][("SOXX", "5m")]; bad = 0
for q in y.itertuples():
    if not np.isfinite(q.tp): continue
    w = D.iloc[q.j:q.E+1]; long = q.sd > 0; res = None
    for n, (t, b) in enumerate(w.iterrows()):
        if (b.l <= q.st) if long else (b.h >= q.st): res = q.st if n == 0 else (min(b.o, q.st) if long else max(b.o, q.st)); break
        if n and ((b.h >= q.tp) if long else (b.l <= q.tp)): res = q.tp; break
    if res is None: res = w.c.iloc[-1]
    v = (res / q.px - 1) if long else (1 - res / q.px); bad += abs(v - q.r) > 1e-9
    assert (q.st < q.px < q.tp) if long else (q.st > q.px > q.tp)
print("거래", y.tp.notna().sum(), "안 맞는 것", bad); K = lambda i: D.index[i].tz_convert("Asia/Seoul").strftime("%m/%d %H:%M")
for q in y[y.rr >= 1].tail(6).itertuples(): print("롱" if q.sd > 0 else "숏", "털기", K(q.t0), "끝점", K(q.x), "FVG", K(q.i), "확정", K(q.s), "진입", K(q.j), round(q.px, 2), "손절", round(q.st, 2), "익절", round(q.tp, 2), f"{q.r*300-.2:+.2f}%")
