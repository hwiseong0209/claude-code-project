"""나스닥 레버리지(QQQ·QLD·TQQQ)에 VIX를 섞어 판단하면 나아지는가. 수수료 0.1%, 0.25배 이상 차이날 때만 조정.
V0 변동성50%           : L = 50% / 최근20일 실제 변동성 (최대 3배)  ← 기준
V1 VIX 단계            : VIX<15 3배 / <20 2배 / <30 1배 / 30 이상 현금
V2 VXN 목표            : L = 50% / VXN(나스닥 내재변동성)  (실제 변동성 대신 시장이 예상하는 변동성)
V3 둘 중 작은 값        : min(V0, V2)
V4 V0 + 역전 차단       : VIX > VIX3M(공포 구간) 이면 최대 1배
V5 V0 + 역전 시 현금     : VIX > VIX3M 이면 현금
V6 V0 + 공포 꺾이면 매수 : 최근 20일 VIX 최고 30 이상 & 지금 VIX가 그 최고의 75% 아래로 꺾이면 최소 2배 (V자 반등 잡기)
V7 V5 + V6
"""
import contextlib
import io
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    import verify_final as VF
import vol_premium as VP  # noqa: E402
from common import REPORTS  # noqa: E402

rq, r2, r3, cash, idx = VF.rq, VF.r2, VF.r3, VF.cash, VF.idx
rv = rq.rolling(20).std() * np.sqrt(252)
vix = VP.px("%5EVIX", "close").reindex(idx).ffill()
v3 = VP.px("%5EVIX3M", "close").reindex(idx).ffill()
vxn = VP.px("%5EVXN", "close").reindex(idx).ffill()


def sim(Lt, band=0.25, fee=0.001):
    Lt = Lt.clip(0, 3).fillna(0).round(1)
    eq, w, out = 1.0, (0.0, 0.0, 0.0), []
    for i in range(1, len(idx)):
        c = cash.iloc[i]
        eq *= 1 + w[0] * rq.iloc[i] + w[1] * r2.iloc[i] + w[2] * r3.iloc[i] + (1 - sum(w)) * c
        L = Lt.iloc[i]
        cur = w[0] + 2 * w[1] + 3 * w[2]
        if abs(L - cur) >= band or (L == 0 and cur > 0):
            nw = (L, 0.0, 0.0) if L <= 1 else ((2 - L, L - 1, 0.0) if L <= 2 else (0.0, 3 - L, L - 2))
            eq *= 1 - fee * sum(abs(a - b) for a, b in zip(nw, w))
            w = nw
        out.append(eq)
    return pd.Series(out, index=idx[1:])


def variants():
    V0 = (0.5 / rv).clip(upper=3)
    V1 = pd.Series(np.select([vix < 15, vix < 20, vix < 30], [3.0, 2.0, 1.0], 0.0), index=idx).where(vix.notna())
    V2 = (0.5 / (vxn / 100)).clip(upper=3)
    V3 = pd.concat([V0, V2], axis=1).min(axis=1)
    back = (vix > v3)
    V4 = V0.where(~back, V0.clip(upper=1))
    V5 = V0.where(~back, 0)
    peak = vix.rolling(20).max()
    turn = (peak >= 30) & (vix < 0.75 * peak)
    V6 = V0.where(~turn, V0.clip(lower=2))
    V7 = V5.where(~turn, V5.clip(lower=2))
    return {"V0 변동성50%(기준)": V0, "V1 VIX 단계": V1, "V2 VXN 목표": V2, "V3 실제·VXN 중 작은값": V3,
            "V4 역전시 최대1배": V4, "V5 역전시 현금": V5, "V6 공포 꺾이면 매수": V6, "V7 역전현금+꺾이면매수": V7}


def stats(eq, a, b=None):
    e = eq[(eq.index >= a) & ((eq.index <= b) if b else True)]
    e = e / e.iloc[0]
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    m = e.resample("ME").last().pct_change().dropna()
    return (e.iloc[-1] ** (1 / yrs) - 1) * 100, (e / e.cummax() - 1).min() * 100, m.mean() * 100


if __name__ == "__main__":
    rows = []
    for name, Lt in variants().items():
        eq = sim(Lt)
        row = dict(전략=name)
        for lab, a, b in (("2007~", "2007-01-03", None), ("2010~", "2010-02-12", None), ("07~16", "2007-01-03", "2016-12-31"), ("17~26", "2017-01-01", None)):
            c, d, m = stats(eq, a, b)
            row[f"{lab} 연"], row[f"{lab} 낙폭"] = c, d
            if lab == "2010~":
                row["2010~ 월평균"] = m
        e = eq[eq.index >= "2025-04-07"]
        row["25.4.7~지금"] = (e.iloc[-1] / e.iloc[0] - 1) * 100
        e = eq[(eq.index >= "2022-01-01") & (eq.index <= "2022-12-31")]
        row["2022년"] = (e.iloc[-1] / e.iloc[0] - 1) * 100
        row["지금목표"] = round(float(Lt.clip(0, 3).iloc[-1]), 1)
        rows.append(row)
    for name, r in (("(비교) QLD 보유", r2), ("(비교) TQQQ 보유", r3)):
        eq = (1 + r.fillna(0)).cumprod()
        row = dict(전략=name)
        for lab, a, b in (("2007~", "2007-01-03", None), ("2010~", "2010-02-12", None), ("07~16", "2007-01-03", "2016-12-31"), ("17~26", "2017-01-01", None)):
            c, d, m = stats(eq, a, b)
            row[f"{lab} 연"], row[f"{lab} 낙폭"] = c, d
            if lab == "2010~":
                row["2010~ 월평균"] = m
        e = eq[eq.index >= "2025-04-07"]
        row["25.4.7~지금"] = (e.iloc[-1] / e.iloc[0] - 1) * 100
        e = eq[(eq.index >= "2022-01-01") & (eq.index <= "2022-12-31")]
        row["2022년"] = (e.iloc[-1] / e.iloc[0] - 1) * 100
        rows.append(row)
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(REPORTS, "vix_mix.csv"), index=False)
    pd.set_option("display.width", 260)
    print(res.round(1).to_string(index=False))
    print("지금 VIX", round(vix.iloc[-1], 1), "VIX3M", round(v3.iloc[-1], 1), "VXN", round(vxn.iloc[-1], 1), "실제변동성", round(rv.iloc[-1] * 100, 1), "기준일", idx[-1].date())
