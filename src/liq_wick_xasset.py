"""꼬리 잡기 규칙을 다른 코인(SOL·XRP·DOGE·BNB)에 그대로 적용 — ETH에서 나온 규칙 범위를 미리 고정.

고정 규칙: 10초 청산합계 >= $10만 또는 $25만 감지 -> 감지가 대비 0.3%/0.5% 지정가 (5분 유효)
          익절 4종 x 손절 3종(12조합) 평균. 체결은 '뚫고 지나가야' 인정(일반) + 엄격(0.05% 더) 둘 다.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import REPORTS  # noqa: E402
import liq_seconds as LS  # noqa: E402

MAKER, TAKER = 0.0002, 0.0007


def trades_for(sym, side_long, W, T, X, V, strict):
    secs, C, H, Lo = LS.full_seconds(LS.sec_prices(sym))
    lq = LS.liqs(sym)
    ev, _ = LS.events(lq, secs, side_long, W, T)
    n = len(C)
    ev = ev[ev + 3700 < n]
    d = 1 if side_long else -1
    out = []
    for e in ev:
        P0 = C[e]
        lim = P0 * (1 - d * X)
        a = e + 1
        hit = np.flatnonzero(Lo[a:a + V] < lim * (1 - strict)) if d > 0 else np.flatnonzero(H[a:a + V] > lim * (1 + strict))
        if len(hit) == 0:
            continue
        f = a + hit[0]
        sh, sl_, sc = H[f:f + 3600], Lo[f:f + 3600], C[f:f + 3600]
        fav = (sh / lim - 1) if d > 0 else (1 - sl_ / lim)
        adv = (1 - sl_ / lim) if d > 0 else (sh / lim - 1)
        rs = []
        for tp in (0.003, 0.005, 0.01, X / (1 - d * X) if d > 0 else X / (1 + X)):
            for sl in (0.005, 0.01, 0.02):
                th = fav >= tp
                th[0] = False
                ts = adv >= sl
                i_tp = np.argmax(th) if th.any() else 10**9
                i_sl = np.argmax(ts) if ts.any() else 10**9
                if i_sl <= i_tp and i_sl < 10**9:
                    rs.append(-sl - MAKER - TAKER)
                elif i_tp < 10**9:
                    rs.append(tp - 2 * MAKER)
                else:
                    rs.append(d * (sc[-1] / lim - 1) - MAKER - TAKER)
        out.append((secs[e], np.mean(rs)))
    return len(ev), out


if __name__ == "__main__":
    rows = []
    for sym in ["ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "BNBUSDT", "BTCUSDT"]:
        for side_long in (True, False):
            for T in (100_000, 250_000):
                for X in (0.003, 0.005):
                    for strict in (0.0, 0.0005):
                        nev, tr = trades_for(sym, side_long, 10, T, X, 300, strict)
                        if not tr:
                            rows.append(dict(코인=sym[:-4], 방향="롱청산→매수" if side_long else "숏청산→매도", 기준=T, 오프셋=f"{X*100:.1f}%",
                                             엄격=strict > 0, 이벤트=nev, 체결=0))
                            continue
                        t = np.array([x[0] for x in tr])
                        r = np.array([x[1] for x in tr]) * 100
                        row = dict(코인=sym[:-4], 방향="롱청산→매수" if side_long else "숏청산→매도", 기준=T, 오프셋=f"{X*100:.1f}%",
                                   엄격=strict > 0, 이벤트=nev, 체결=len(r), 평균=r.mean(), 중앙=np.median(r),
                                   승률=(r > 0).mean() * 100, t값=r.mean() / (r.std(ddof=1) / np.sqrt(len(r))) if len(r) > 2 else np.nan)
                        for per, m in (("앞", t < LS.SPLIT), ("뒤", t >= LS.SPLIT)):
                            row[f"체결_{per}"] = int(m.sum())
                            row[f"평균_{per}"] = r[m].mean() if m.any() else np.nan
                        rows.append(row)
        print("done", sym, flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(REPORTS, "liq_wick_xasset.csv"), index=False)
    pd.set_option("display.width", 250)
    print(res.round(3).to_string(index=False))
