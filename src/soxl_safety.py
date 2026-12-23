"""SOXL 분할매매 재현판에 안전장치를 넣어 비교 (2025.01 ~ 2026.11.24, 실제 SOXL 정규장 종가).

기본 규칙은 soxl_replicate.py 와 동일 (매수 4%씩, 묶음별 +3% 익절, 평단 절반 아래면 1/3 매도).
안전장치
- ma: 종가가 N일 이동평균 아래면 '새 매수' 금지 (보유분 매도 규칙은 그대로)
- cap: 원금 대비 투입 한도 (예 0.4 = 40%까지만)
- stop: 평단 대비 -stop 이하로 마감하면 전량 손절
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import REPORTS  # noqa: E402
from soxl_replicate import FEE, soxl_daily  # noqa: E402


def simulate(close, w=4, s=0.03, cut=0.5, ma=None, cap=1.0, stop=None, start="2024-12-31"):
    mav = close.rolling(ma).mean() if ma else None
    px = close[close.index >= start]
    cash, base, lots, rows, last_cut = 1.0, 1.0, [], [], -99
    prev = px.iloc[0]
    for i, (dt, p) in enumerate(px.iloc[1:].items(), start=1):
        realized = 0.0
        keep = []
        for bp, q in lots:
            if p >= bp * (1 + s):
                cash += q * p * (1 - FEE)
                realized += q * (p * (1 - FEE) - bp * (1 + FEE))
            else:
                keep.append([bp, q])
        lots = keep
        if lots:
            qty = sum(q for _, q in lots)
            avg = sum(bp * q for bp, q in lots) / qty
            if stop is not None and p <= avg * (1 - stop):            # 전량 손절
                for bp, q in lots:
                    cash += q * p * (1 - FEE)
                    realized += q * (p * (1 - FEE) - bp * (1 + FEE))
                lots = []
            elif p < avg * cut and i - last_cut >= 5:                  # 원래 규칙: 1/3 매도
                for lot in lots:
                    sell = lot[1] / 3
                    cash += sell * p * (1 - FEE)
                    realized += sell * (p * (1 - FEE) - lot[0] * (1 + FEE))
                    lot[1] -= sell
                last_cut = i
        allow = True
        if ma:
            m = mav.get(dt, np.nan)
            allow = (not np.isnan(m)) and p >= m
        if not lots:
            base = cash
            orders = [(prev * 1.02, 0.04), (prev * 0.995, 0.08)]
        else:
            orders = [(prev * 0.995, w / 100), (prev * 0.99, w / 100)]
        invested = sum(bp * q for bp, q in lots) / base if lots else 0.0
        if allow:
            for lim, wt in orders:
                room = max(0.0, cap - invested) * base
                amt = min(wt * base, cash, room)
                if p <= lim and amt > 1e-9:
                    lots.append([p, amt / (p * (1 + FEE))])
                    cash -= amt
                    invested += amt / base
        mtm = cash + sum(q * p for _, q in lots)
        rows.append(dict(date=dt, realized=realized, mtm=mtm, invested=invested))
        prev = p
    return pd.DataFrame(rows).set_index("date")


def summarize(df, name):
    mt = df["mtm"]
    mon = mt.resample("ME").last()
    mret = mon / mon.shift(1).fillna(1.0) - 1
    real = (1 + df["realized"].resample("ME").sum() / mon.shift(1).fillna(1.0))
    p = lambda a, b: (mt[:b].iloc[-1] / (mt[:a].iloc[-1] if len(mt[:a]) else 1.0) - 1) * 100  # noqa: E731
    return dict(
        규칙=name,
        **{"2025년": round(p("2024-12-31", "2025-12-31"), 1),
           "2026년1~8월": round(p("2025-12-31", "2026-08-31"), 1),
           "2026년9~11월": round(p("2026-08-31", "2026-11-30"), 1),
           "전체": round((mt.iloc[-1] - 1) * 100, 1),
           "월평균(실제)": round(((mt.iloc[-1]) ** (1 / len(mon)) - 1) * 100, 2),
           "최대낙폭": round((mt / mt.cummax() - 1).min() * 100),
           "최악의달": round(mret.min() * 100, 1),
           "플러스달": f"{(mret > 0).mean() * 100:.0f}%",
           "판것만_플러스달": f"{(real > 1).mean() * 100:.0f}%"})


if __name__ == "__main__":
    c = soxl_daily()
    variants = {
        "원래 규칙(재현)": {},
        "추세필터 50일": dict(ma=50),
        "추세필터 100일": dict(ma=100),
        "투입한도 60%": dict(cap=0.6),
        "투입한도 40%": dict(cap=0.4),
        "손절 -35%": dict(stop=0.35),
        "손절 -25%": dict(stop=0.25),
        "50일필터+한도40%": dict(ma=50, cap=0.4),
        "50일필터+손절-25%": dict(ma=50, stop=0.25),
        "50일필터+한도40%+손절-25%": dict(ma=50, cap=0.4, stop=0.25),
        "100일필터+한도40%+손절-25%": dict(ma=100, cap=0.4, stop=0.25),
    }
    rows = [summarize(simulate(c, **kw), nm) for nm, kw in variants.items()]
    b = c[c.index >= "2024-12-31"]
    bh = b / b.iloc[0]
    rows.append(dict(규칙="(비교) SOXL 그냥 보유", **{"2025년": round((b[:"2025-12-31"].iloc[-1] / b.iloc[0] - 1) * 100, 1),
                "2026년1~8월": round((b[:"2026-08-31"].iloc[-1] / b[:"2025-12-31"].iloc[-1] - 1) * 100, 1),
                "2026년9~11월": round((b.iloc[-1] / b[:"2026-08-31"].iloc[-1] - 1) * 100, 1),
                "전체": round((bh.iloc[-1] - 1) * 100, 1), "최대낙폭": round((bh / bh.cummax() - 1).min() * 100)}))
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(REPORTS, "soxl_safety.csv"), index=False)
    pd.set_option("display.width", 250)
    print(res.to_string(index=False))
