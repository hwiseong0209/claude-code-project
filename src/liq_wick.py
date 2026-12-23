"""'꼬리 잡기' 초 단위 검증: 청산 몰림 감지 -> 반대쪽에 지정가를 걸어 강제 물량을 받아줌.

롱청산 몰림 -> 감지가 x(1-X) 지정가 매수 / 숏청산 몰림 -> 감지가 x(1+X) 지정가 매도
체결: 가격이 지정가를 '뚫어야'(엄격: 0.05% 더) 인정. 체결 초에는 익절 불가.
비용: 지정가 0.02%, 시장가(손절·시간) 0.07%
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import REPORTS  # noqa: E402
import liq_seconds as LS  # noqa: E402

MAKER, TAKER = 0.0002, 0.0007


def run():
    P = {s: LS.full_seconds(LS.sec_prices(s)) for s in ["BTCUSDT", "ETHUSDT"]}
    Lq = {c: LS.liqs(c) for c in ["BTCUSDT", "ETHUSDT"]}
    rows = []
    for sym in ["BTCUSDT", "ETHUSDT"]:
        secs, C, H, Lo = P[sym]
        n = len(C)
        for side_long in (True, False):
            d = 1 if side_long else -1          # 롱청산 -> 지정가 매수(롱), 숏청산 -> 지정가 매도(숏)
            for W, T in ((10, 100_000), (10, 250_000), (30, 500_000)):
                ev, _ = LS.events(Lq[sym], secs, side_long, W, T)
                ev = ev[ev + 3700 < n]
                if len(ev) < 10:
                    continue
                for X in (0.003, 0.005, 0.01, 0.015):
                    for V in (60, 300):
                        for strict in (0.0, 0.0005):
                            res = {}
                            for k_, e in enumerate(ev):
                                P0 = C[e]
                                lim = P0 * (1 - d * X)
                                a = e + 1
                                if d > 0:
                                    hit = np.flatnonzero(Lo[a:a + V] < lim * (1 - strict))
                                else:
                                    hit = np.flatnonzero(H[a:a + V] > lim * (1 + strict))
                                if len(hit) == 0:
                                    continue
                                f = a + hit[0]
                                seg_h, seg_l, seg_c = H[f:f + 3600], Lo[f:f + 3600], C[f:f + 3600]
                                fav = (seg_h / lim - 1) if d > 0 else (1 - seg_l / lim)
                                adv = (1 - seg_l / lim) if d > 0 else (seg_h / lim - 1)
                                for tp_name, tp in (("+0.3%", 0.003), ("+0.5%", 0.005), ("+1%", 0.01), ("감지가 복귀", X / (1 - d * X) if d > 0 else X / (1 + X))):
                                    for sl in (0.005, 0.01, 0.02):
                                        th = fav >= tp
                                        th[0] = False
                                        ts = adv >= sl
                                        i_tp = np.argmax(th) if th.any() else 10**9
                                        i_sl = np.argmax(ts) if ts.any() else 10**9
                                        if i_sl <= i_tp and i_sl < 10**9:
                                            r = -sl - MAKER - TAKER
                                        elif i_tp < 10**9:
                                            r = tp - 2 * MAKER
                                        else:
                                            r = d * (seg_c[-1] / lim - 1) - MAKER - TAKER
                                        res.setdefault((tp_name, sl), []).append((secs[e], r))
                            for (tp_name, sl), lst in res.items():
                                arr = np.array(lst)
                                t, r = arr[:, 0], arr[:, 1]
                                for per, m in (("앞", t < LS.SPLIT), ("뒤", t >= LS.SPLIT), ("전체", np.ones(len(r), bool))):
                                    g = r[m]
                                    if len(g) == 0:
                                        continue
                                    rows.append(dict(종목=sym[:3], 방향="롱청산→지정가매수" if side_long else "숏청산→지정가매도",
                                                     창=W, 기준=T, 오프셋=X, 유효=V, 엄격=strict > 0, 익절=tp_name, 손절=sl,
                                                     기간=per, 이벤트=len(ev), n=len(g), 체결률=len(r) / len(ev) * 100,
                                                     승률=(g > 0).mean() * 100, 평균=g.mean() * 100, 중앙=np.median(g) * 100))
            print("done", sym, side_long, flush=True)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    res = run()
    res.to_parquet(os.path.join(REPORTS, "liq_wick.parquet"))
    key = ["종목", "방향", "창", "기준", "오프셋", "유효", "엄격", "익절", "손절"]
    piv = res.pivot_table(index=key, columns="기간", values=["n", "승률", "평균", "중앙", "체결률"], aggfunc="first").reset_index()
    piv.columns = [a if not b else f"{a}_{b}" for a, b in piv.columns]
    ok = piv[(piv.n_앞 >= 10) & (piv.n_뒤 >= 10)]
    both = ok[(ok.평균_앞 > 0) & (ok.평균_뒤 > 0) & (ok.중앙_앞 > 0) & (ok.중앙_뒤 > 0)]
    print("조합:", len(piv), "| 앞·뒤 각 10건 이상:", len(ok), "| 앞·뒤 모두 평균·중앙 플러스:", len(both))
    pd.set_option("display.width", 260)
    pd.set_option("display.max_columns", 30)
    cols = key + ["n_앞", "승률_앞", "평균_앞", "n_뒤", "승률_뒤", "평균_뒤", "체결률_전체"]
    print(both.sort_values("평균_뒤", ascending=False)[cols].head(30).round(2).to_string(index=False))
    print("\n[방향·엄격 여부별 평균 수익 분포(전체)]")
    print(piv[piv.n_전체 >= 20].groupby(["종목", "방향", "엄격"])["평균_전체"].describe(percentiles=[.5, .9]).round(3).to_string())
