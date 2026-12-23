"""추세 후보 검증: (1) 기간 민감도 (2) 슬리피지 크게 (3) 펀딩비 차익과 합치기.
선물이 실제로 있던 기간에만 매매, 실제 펀딩비 사용 (trend_long.py 와 동일 조건).
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, REPORTS  # noqa: E402
import trend_long as TL  # noqa: E402
import trend_portfolio as T  # noqa: E402


def setup():
    df = TL.load()
    O, H, L, C = (df.pivot(index="ts", columns="sym", values=c).sort_index() for c in ["open", "high", "low", "close"])
    Fraw = pd.DataFrame(np.nan, index=C.index, columns=C.columns)
    for s in C.columns:
        fs = sorted(glob.glob(os.path.join(DATA, "raw", "funding_all", f"{s}USDT-fundingRate-*.zip")))
        if fs:
            d = pd.concat(TL.read_zip(f, ["calc_time", "funding_interval_hours", "last_funding_rate"]) for f in fs)
            d["ts"] = pd.to_datetime(d.calc_time.astype("int64"), unit="ms", utc=True)
            Fraw[s] = d.groupby(d.ts.dt.floor("1D")).last_funding_rate.sum().reindex(C.index)
    return O, H, L, C, Fraw.notna(), Fraw.fillna(0)


def run(W, O, F, perp, G=3):
    net, Wf = TL.run_portfolio(W.where(perp, 0), O, F, G)
    return net[net.index >= "2019-10-01"], Wf


def summary(net, name):
    eq = (1 + net).cumprod()
    yrs = len(net) / 365
    y = TL.yearly(net)
    return dict(전략=name, 연수익=round((eq.iloc[-1] ** (1 / yrs) - 1) * 100, 1),
                최대낙폭=round((eq / eq.cummax() - 1).min() * 100), 샤프=round(net.mean() / net.std() * np.sqrt(365), 2),
                y2025=round(y.get(2025, np.nan), 1), y2026=round(y.get(2026, np.nan), 1),
                ex2021=round((((1 + net[net.index.year != 2021]).prod()) ** (365 / (net.index.year != 2021).sum()) - 1) * 100, 1))


if __name__ == "__main__":
    O, H, L, C, perp, F = setup()
    Cp = C.where(perp)
    out = []
    print("=== (1) 기간 민감도 (터틀: 1회 위험 0.25% / TSMOM: 변동성 10%) ===")
    turtle_nets, ts_nets = [], []
    for N in [10, 15, 20, 30, 40, 55]:
        net, _ = run(T.turtle(H, L, C, O, N, 0.0025), O, F, perp)
        turtle_nets.append(net)
        out.append(summary(net, f"터틀 {N}일"))
    for lb in [10, 20, 30, 60, 90]:
        net, _ = run(T.tsmom(Cp, lb, 0.1), O, F, perp)
        ts_nets.append(net)
        out.append(summary(net, f"TSMOM {lb}일"))
    blend_t = pd.concat(turtle_nets, axis=1).mean(axis=1)
    blend_m = pd.concat(ts_nets, axis=1).mean(axis=1)
    out.append(summary(blend_t, "터틀 6개 기간 균등 혼합"))
    out.append(summary(blend_m, "TSMOM 5개 기간 균등 혼합"))
    print(pd.DataFrame(out).to_string(index=False))

    print("\n=== (2) 슬리피지 크게 (편도 비용) ===")
    out2 = []
    for cost in [0.0007, 0.0015, 0.0025, 0.0035]:
        T.COST = cost
        a, _ = run(T.turtle(H, L, C, O, 20, 0.0025), O, F, perp)
        b, _ = run(T.tsmom(Cp, 30, 0.1), O, F, perp)
        out2.append(summary(a, f"터틀20 편도 {cost*100:.2f}%"))
        out2.append(summary(b, f"TSMOM30 편도 {cost*100:.2f}%"))
        out2.append(summary(blend_t if cost == 0.0007 else pd.concat([run(T.turtle(H, L, C, O, N, 0.0025), O, F, perp)[0] for N in [10, 15, 20, 30, 40, 55]], axis=1).mean(axis=1), f"터틀 혼합 편도 {cost*100:.2f}%"))
    T.COST = 0.0007
    print(pd.DataFrame(out2).to_string(index=False))

    print("\n=== (3) 펀딩비 차익과 합치기 (BTC·ETH 현물롱+선물숏, 항상 보유, 자본 1.5배 필요) ===")
    arb = []
    for s in ["BTC", "ETH"]:
        f = F[s].where(perp[s], 0)
        arb.append(f / 1.5)
    arb = pd.concat(arb, axis=1).mean(axis=1)
    arb = arb[arb.index >= "2019-10-01"]
    out3 = [summary(arb, "펀딩비 차익만")]
    for wt in [0.5, 0.7]:
        mix = wt * blend_t.reindex(arb.index).fillna(0) + (1 - wt) * arb
        out3.append(summary(mix, f"터틀혼합 {int(wt*100)}% + 차익 {int((1-wt)*100)}%"))
    out3.append(summary(blend_t, "터틀혼합 100%"))
    print(pd.DataFrame(out3).to_string(index=False))
    pd.DataFrame(out + out2 + out3).to_csv(os.path.join(REPORTS, "trend_checks.csv"), index=False)
