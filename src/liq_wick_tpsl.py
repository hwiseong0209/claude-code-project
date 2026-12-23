"""꼬리 잡기: 손절은 좁게·익절은 크게 하면 나아지는가? (초 단위 백테스트, liq_wick과 같은 체결 규칙)
기준 $10만/10초, 오프셋 0.3%·0.5%, 5분 유효. 익절 0.3~3% x 손절 0.3~2%, 최대 1시간(연장판: 4시간).
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import REPORTS  # noqa: E402
import liq_seconds as LS  # noqa: E402

MAKER, TAKER = 0.0002, 0.0007
TPS = (0.003, 0.005, 0.01, 0.02, 0.03)
SLS = (0.003, 0.005, 0.01, 0.02)

rows = []
for sym in ("ETHUSDT", "BTCUSDT", "SOLUSDT"):
    secs, C, H, Lo = LS.full_seconds(LS.sec_prices(sym))
    lq = LS.liqs(sym)
    n = len(C)
    for side_long in (True, False):
        d = 1 if side_long else -1
        ev, _ = LS.events(lq, secs, side_long, 10, 100_000)
        for HOLD in (3600, 14400):
            evv = ev[ev + HOLD + 400 < n]
            evv = evv[(secs[np.minimum(evv + HOLD + 301, n - 1)] // 86400) == (secs[evv] // 86400)]   # 보유 구간이 다음 표본일로 넘어가지 않게
            for X in (0.003, 0.005):
                for strict in (0.0, 0.0005):
                    res = {}
                    for e in evv:
                        lim = C[e] * (1 - d * X)
                        a = e + 1
                        hit = np.flatnonzero(Lo[a:a + 300] < lim * (1 - strict)) if d > 0 else np.flatnonzero(H[a:a + 300] > lim * (1 + strict))
                        if len(hit) == 0:
                            continue
                        f = a + hit[0]
                        sh, sl_, sc = H[f:f + HOLD], Lo[f:f + HOLD], C[f:f + HOLD]
                        fav = (sh / lim - 1) if d > 0 else (1 - sl_ / lim)
                        adv = (1 - sl_ / lim) if d > 0 else (sh / lim - 1)
                        for tp in TPS:
                            th = fav >= tp
                            th[0] = False
                            i_tp = np.argmax(th) if th.any() else 10**9
                            for sl in SLS:
                                ts = adv >= sl
                                i_sl = np.argmax(ts) if ts.any() else 10**9
                                if i_sl <= i_tp and i_sl < 10**9:
                                    r = -sl - MAKER - TAKER
                                elif i_tp < 10**9:
                                    r = tp - 2 * MAKER
                                else:
                                    r = d * (sc[-1] / lim - 1) - MAKER - TAKER
                                res.setdefault((tp, sl), []).append((secs[e], r))
                    for (tp, sl), lst in res.items():
                        arr = np.array(lst)
                        t, r = arr[:, 0], arr[:, 1] * 100
                        row = dict(코인=sym[:3], 방향="롱청산→매수" if side_long else "숏청산→매도", 보유=f"{HOLD // 3600}시간",
                                   오프셋=X * 100, 엄격=strict > 0, 익절=tp * 100, 손절=sl * 100, 체결=len(r),
                                   승률=(r > 0).mean() * 100, 평균=r.mean())
                        for per, m in (("앞", t < LS.SPLIT), ("뒤", t >= LS.SPLIT)):
                            row[f"평균_{per}"] = r[m].mean() if m.any() else np.nan
                        rows.append(row)
        print("done", sym, side_long, flush=True)
res = pd.DataFrame(rows)
res.to_csv(os.path.join(REPORTS, "liq_wick_tpsl.csv"), index=False)
print(len(res))
