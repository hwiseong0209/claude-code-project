"""변동성 매도(보험 파는 쪽) 검증: 승률 높고 수익도 나는 대표 구조.
A) CBOE S&P500 풋매도 지수(^PUT, 1996~): 매달 등가격 풋 매도 + 담보는 단기국채. 레버리지 L = 담보 대비 풋을 L배 판 것.
B) VIX 선물 매도(-1 x VIXY 일간, 2011~): 그냥 / 콘탱고일 때만(VIX < VIX3M) / +VIX9D<VIX 확인. 비중 0.5·1배.
   신호: t일 종가 -> t+1일 수익. 전환 비용 0.1%, 운용보수 연 1%.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, REPORTS  # noqa: E402

Y = os.path.join(DATA, "raw", "yahoo")


def px(t, col="adj"):
    d = json.load(open(os.path.join(Y, f"{t}.json")))
    r = d["chart"]["result"][0]
    idx = pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)
    s = pd.Series(r["indicators"]["adjclose"][0]["adjclose"] if col == "adj" and "adjclose" in r["indicators"] else r["indicators"]["quote"][0]["close"], index=idx)
    return s[~s.index.duplicated()].dropna()


def stats(r, name, **meta):
    r = r.dropna()
    eq = (1 + r).cumprod()
    yrs = (r.index[-1] - r.index[0]).days / 365.25
    m = (1 + r).resample("ME").prod() - 1
    y = (1 + r).resample("YE").prod() - 1
    act = r[r != 0]
    return dict(meta, 전략=name, 기간=f"{r.index[0]:%Y}~", 연복리=(eq.iloc[-1] ** (1 / yrs) - 1) * 100 if eq.iloc[-1] > 0 else -100,
                낙폭=(eq / eq.cummax() - 1).min() * 100, 월평균=m.mean() * 100, 월승률=(m > 0).mean() * 100,
                일승률=(act > 0).mean() * 100 if len(act) else np.nan, 최악월=m.min() * 100, 최악연=y.min() * 100,
                보유비중=(r != 0).mean() * 100)


if __name__ == "__main__":
    rows = []
    irx = pd.read_parquet(os.path.join(DATA, "yahoo_IRX_1d.parquet"))["close"]
    irx.index = pd.to_datetime(irx.index).tz_localize(None) if getattr(irx.index, "tz", None) else pd.to_datetime(irx.index)
    # A) 풋매도 지수
    put = px("%5EPUT", "close").pct_change()
    spy = px("SPY").pct_change()
    cash = (irx.reindex(put.index).ffill() / 100 / 252).fillna(0)
    for st in ("1997-01-01", "2010-01-01"):
        for L in (1, 2, 3):
            r = (L * (put - cash) + cash)[put.index >= st]
            rows.append(stats(r, f"풋매도 지수 {L}배", 구분="A 풋매도"))
        rows.append(stats(spy[spy.index >= st], "(비교) S&P500 보유", 구분="A 풋매도"))
    # B) VIX 선물 매도
    vixy = px("VIXY").pct_change()
    vix, v3, v9 = px("%5EVIX", "close"), px("%5EVIX3M", "close"), px("%5EVIX9D", "close")
    idx = vixy.index
    vix, v3, v9 = vix.reindex(idx).ffill(), v3.reindex(idx).ffill(), v9.reindex(idx).ffill()
    short = -vixy
    sigs = {"항상": pd.Series(1.0, index=idx),
            "콘탱고만(VIX<VIX3M)": (vix < v3).astype(float),
            "콘탱고 강할때(VIX/VIX3M<0.9)": (vix / v3 < 0.9).astype(float),
            "콘탱고+단기안정(VIX9D<VIX<VIX3M)": ((vix < v3) & (v9 < vix)).astype(float)}
    for name, s in sigs.items():
        for w in (0.5, 1.0):
            pos = s.shift(1).fillna(0) * w           # 어제 종가 신호 -> 오늘 수익
            r = pos * short - pos.diff().abs().fillna(0) * 0.001 - pos * 0.01 / 252
            r = r + (1 - pos) * (irx.reindex(idx).ffill() / 100 / 252).fillna(0)
            for st in ("2011-01-01", "2018-03-01"):
                rows.append(stats(r[r.index >= st], f"VIX매도 {name} {w}배", 구분="B VIX매도"))
    svxy = px("SVXY").pct_change()
    for st in ("2011-01-01", "2018-03-01"):
        rows.append(stats(svxy[svxy.index >= st], "(비교) SVXY 실제 보유", 구분="B VIX매도"))
        rows.append(stats(spy[spy.index >= st], "(비교) S&P500 보유", 구분="B VIX매도"))
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(REPORTS, "vol_premium.csv"), index=False)
    pd.set_option("display.width", 260)
    pd.set_option("display.max_rows", 200)
    print(res.round(1).to_string(index=False))
