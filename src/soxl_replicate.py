"""'프로반' SOXL 분할매매 재현 — 카드/일지에서 읽은 규칙을 실제 SOXL 종가(정규장)로 시뮬레이션.

규칙(추정)
- 원금 100 기준 '비중' 단위로 매수(사이클 첫날 4%+8%, 이후 매일 두 번 각 w%)
- 매수: LOC(종가가 지정가 이하로 마감하면 종가에 체결). 첫날: 전일종가 x1.02, x0.995 / 이후: 전일종가 x0.995, x0.99
- 매도: 각 매수 묶음을 자기 매수가 x(1+s) 이상으로 마감하면 LOC 매도
- 손절: 종가 < 평단 x 0.5 이면 보유 1/3 즉시 매도(5거래일에 한 번)
- 보유 물량이 0이 되면 사이클 종료, 다음날 새 사이클(그때 계좌를 새 원금 100으로)
- 수수료: 매매마다 0.1%
월 수익률 두 가지: (1) '판 것만' = 그 달 확정 손익 / 월초 계좌  (2) '실제' = 월말 평가액 / 월초 평가액 - 1
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, REPORTS  # noqa: E402

FEE = 0.001


def soxl_daily():
    k = pd.read_parquet(os.path.join(DATA, "stock_SOXL_1m.parquet"))
    et = k.index.tz_convert("America/New_York")
    mins = et.hour * 60 + et.minute
    m = (mins >= 570) & (mins < 960) & (et.weekday < 5)
    d = k[m].groupby(et[m].date)["close"].last()
    d.index = pd.to_datetime(d.index)
    return d


def simulate(close, w=6, s=0.025, cut=0.5, start=None):
    px = close if start is None else close[close.index >= start]
    equity0 = 1.0
    cash, base = 1.0, 1.0           # base = 사이클 시작 계좌(비중 100 기준)
    lots = []                        # [가격, 수량]
    rows, last_cut = [], -99
    prev = px.iloc[0]
    for i, (dt, p) in enumerate(px.iloc[1:].items(), start=1):
        realized = 0.0
        # 매도(LOC): 묶음별 목표가 이상 마감
        keep = []
        for bp, q in lots:
            if p >= bp * (1 + s):
                cash += q * p * (1 - FEE)
                realized += q * (p * (1 - FEE) - bp * (1 + FEE))
            else:
                keep.append([bp, q])
        lots = keep
        # 손절: 평단의 cut 배 아래면 1/3 즉시 매도
        if lots:
            qty = sum(q for _, q in lots)
            avg = sum(bp * q for bp, q in lots) / qty
            if p < avg * cut and i - last_cut >= 5:
                for lot in lots:
                    sell = lot[1] / 3
                    cash += sell * p * (1 - FEE)
                    realized += sell * (p * (1 - FEE) - lot[0] * (1 + FEE))
                    lot[1] -= sell
                last_cut = i
        # 매수(LOC)
        if not lots:
            base = cash + 0.0                    # 새 사이클
            orders = [(prev * 1.02, 0.04), (prev * 0.995, 0.08)]
        else:
            orders = [(prev * 0.995, w / 100), (prev * 0.99, w / 100)]
        for lim, wt in orders:
            amt = min(wt * base, cash)
            if p <= lim and amt > 1e-9:
                q = amt / (p * (1 + FEE))
                lots.append([p, q])
                cash -= amt
        mtm = cash + sum(q * p for _, q in lots)
        invested = sum(bp * q for bp, q in lots) / base if lots else 0
        rows.append(dict(date=dt, close=p, realized=realized, mtm=mtm, invested=invested, cash=cash / base))
        prev = p
    df = pd.DataFrame(rows).set_index("date")
    return df


def monthly(df):
    m = df.resample("ME").agg(realized=("realized", "sum"), mtm_end=("mtm", "last"), close=("close", "last"),
                              max_invest=("invested", "max"))
    m["mtm_start"] = m["mtm_end"].shift(1).fillna(1.0)
    m["판것만%"] = (m["realized"] / m["mtm_start"] * 100).round(1)
    m["실제%"] = ((m["mtm_end"] / m["mtm_start"] - 1) * 100).round(1)
    m["최대투입%"] = (m["max_invest"] * 100).round(0)
    return m[["close", "판것만%", "실제%", "최대투입%"]]


if __name__ == "__main__":
    c = soxl_daily()
    print("SOXL 정규장 종가:", c.index.min().date(), "~", c.index.max().date(), len(c), "일")
    claimed = {1: 6.0, 2: 5.8, 3: 5.2, 4: 6.5, 5: 7.0, 6: 5.6, 7: 0.4, 8: 4.0}
    best = None
    for w in (4, 6, 8):
        for s in (0.02, 0.025, 0.03):
            df = simulate(c, w=w, s=s, start="2025-12-31")
            m = monthly(df)
            jan_aug = m.loc["2026-01":"2026-08", "판것만%"]
            err = np.mean([abs(jan_aug.iloc[i] - claimed[i + 1]) for i in range(min(8, len(jan_aug)))])
            if best is None or err < best[0]:
                best = (err, w, s, df, m)
    err, w, s, df, m = best
    print(f"\n채널 1~8월 표와 가장 비슷한 설정: 매수 {w}%씩, 묶음별 +{s*100:.1f}% 익절 (월 평균 차이 {err:.1f}%p)")
    m["채널 표%"] = [claimed.get(i.month, np.nan) if i.year == 2026 else np.nan for i in m.index]
    pd.set_option("display.width", 200)
    print(m.loc["2026-01":].to_string())
    jan_aug = m.loc["2026-01":"2026-08"]
    print(f"\n1~8월 '판 것만' 복리: {((1 + jan_aug['판것만%'] / 100).prod() - 1) * 100:+.1f}% | 1~8월 실제: {((1 + jan_aug['실제%'] / 100).prod() - 1) * 100:+.1f}%")
    mt = df["mtm"]
    print(f"2026년 전체(~11/24) 실제: {(mt.iloc[-1] / 1.0 - 1) * 100:+.1f}% | 연중 최대 낙폭(평가액 기준): {((mt / mt.cummax()) - 1).min() * 100:.0f}%")
    sep23 = mt[mt.index <= "2026-09-22"].iloc[-1]
    print(f"9/23 이후 실제: {(mt.iloc[-1] / sep23 - 1) * 100:+.1f}%")
    # 같은 규칙을 2025년에 돌리면
    df25 = simulate(c, w=w, s=s, start="2024-12-31")
    m25 = monthly(df25).loc["2025-01":"2025-12"]
    print("\n[같은 규칙, 2025년]")
    print(m25.to_string())
    print(f"2025년 '판 것만' 복리 {((1 + m25['판것만%'] / 100).prod() - 1) * 100:+.1f}% | 실제 {((1 + m25['실제%'] / 100).prod() - 1) * 100:+.1f}% | 최대 낙폭 {((df25.mtm[:'2025-12-31'] / df25.mtm[:'2025-12-31'].cummax()) - 1).min() * 100:.0f}%")
    m.to_csv(os.path.join(REPORTS, "soxl_replicate_monthly.csv"))
