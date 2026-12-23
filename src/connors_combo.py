"""코너스 고승률 4개(RSI2·더블7·누적RSI·%b) 묶음 + 여러 ETF 분산 + 레버리지 -> 월평균 5% 가능한가?
시장별 포지션 = 4개 중 하나라도 보유 중이면 보유(합집합). 진입/청산: 종가(원 규칙) 또는 다음날 시가(현실 체결).
자금 배분: 고정(시장 수로 균등) / 활성(그날 보유 중인 시장끼리 나눔, 1종목 최대 비중 cap)
비용: 편도 0.07% x 레버리지, 100% 초과분 차입이자(단기금리+0.5%)
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, REPORTS  # noqa: E402
import famous10 as F  # noqa: E402

KEYS = ["1 코너스 RSI(2)", "2 더블7", "3 누적 RSI", "4 코너스 %b"]
U = {"지수2(QQQ·SPY)": ["QQQ", "SPY"],
     "지수4": ["QQQ", "SPY", "IWM", "DIA"],
     "지수+섹터13": ["QQQ", "SPY", "IWM", "DIA", "XLK", "XLF", "XLE", "XLV", "XLY", "XLI", "XLP", "XLU", "XLB"],
     "전체20": ["QQQ", "SPY", "IWM", "DIA", "XLK", "XLF", "XLE", "XLV", "XLY", "XLI", "XLP", "XLU", "XLB",
               "EFA", "EEM", "EWJ", "EWZ", "FXI", "GLD", "TLT"]}


def market_pos(df):
    S = F.strategies(df)
    n = len(df)
    pos = np.zeros(n)
    for k in KEYS:
        for a, pe, b, px in S[k]:
            pos[a:b] = 1          # a일 종가에 들고, b일 종가에 정리
    return pd.Series(pos, index=df.index)


def build(tickers, mode):
    """mode: '종가' -> 종가~종가 수익 / '시가' -> 하루 늦게 시가 체결, 시가~시가 수익"""
    P, R = {}, {}
    for t in tickers:
        df = F.yahoo(t)
        pos = market_pos(df)
        if mode == "종가":
            r = df.close.pct_change().shift(-1)            # t일 포지션이 t+1일 종가까지 얻는 수익
        else:
            r = (df.open.shift(-2) / df.open.shift(-1) - 1)  # t일 종가 신호 -> t+1 시가 체결 -> t+2 시가
        P[t], R[t] = pos, r
    P, R = pd.DataFrame(P), pd.DataFrame(R)
    valid = R.notna() & P.notna()
    # 200일선 계산 전(상장 초기) 구간은 신호 없음
    return P.fillna(0).where(valid, 0), R.fillna(0)


def portfolio(P, R, L, sizing, cap, cash):
    K = P.shape[1]
    if sizing == "고정":
        W = P / K
    else:
        n_act = P.sum(axis=1).replace(0, np.nan)
        W = P.div(n_act, axis=0).clip(upper=cap).fillna(0)
    W = W * L
    gross = (W * R).sum(axis=1)
    turn = W.diff().abs().sum(axis=1).fillna(W.abs().sum(axis=1))
    expo = W.sum(axis=1)
    borrow = (expo - 1).clip(lower=0) * (cash.reindex(W.index).ffill().fillna(0) + 0.005 / 252)
    ret = gross - turn * F.COST - borrow
    ret.index = ret.index + pd.offsets.BDay(1)    # 수익이 실현되는 날로 이동(월별 집계용)
    return ret, expo.mean() / L


def stats(ret, start):
    r = ret[ret.index >= start]
    eq = (1 + r).cumprod()
    yrs = (r.index[-1] - r.index[0]).days / 365.25
    m = (1 + r).resample("ME").prod() - 1
    return dict(연복리=(eq.iloc[-1] ** (1 / yrs) - 1) * 100 if eq.iloc[-1] > 0 else -100, 낙폭=(eq / eq.cummax() - 1).min() * 100,
                월평균=m.mean() * 100, 월중앙=m.median() * 100, 월5퍼이상=(m >= 0.05).mean() * 100, 최악월=m.min() * 100,
                손실월=(m < 0).mean() * 100)


if __name__ == "__main__":
    irx = pd.read_parquet(os.path.join(DATA, "yahoo_IRX_1d.parquet"))["close"]
    irx.index = pd.to_datetime(irx.index).tz_localize(None) if getattr(irx.index, "tz", None) else pd.to_datetime(irx.index)
    cash = irx / 100 / 252
    rows = []
    for uname, tick in U.items():
        for mode in ("종가", "시가"):
            P, R = build(tick, mode)
            for sizing, cap in (("고정", 1.0), ("활성", 1.0), ("활성", 0.25)):
                for L in (1, 2, 3, 4, 5, 6):
                    ret, ex = portfolio(P, R, L, sizing, cap, cash)
                    for st in ("2006-01-01", "2016-01-01"):
                        rows.append(dict(종목군=uname, 체결=mode, 배분=f"{sizing}{'' if sizing == '고정' else f'(최대{cap:.0%})'}", 레버리지=L,
                                         기간=st[:4] + "~", 평균보유비중=ex * 100, **stats(ret, st)))
        print("done", uname, flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(REPORTS, "connors_combo.csv"), index=False)
    pd.set_option("display.width", 260)
    pd.set_option("display.max_rows", 400)
    print(res[(res.기간 == "2006~") & (res.체결 == "시가")].round(1).to_string(index=False))
