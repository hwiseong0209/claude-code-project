"""최종 확인 (독립 구현).
A) 주말 정리 vs 보유 — 하루씩 직접 따라가는 방식으로 다시 계산 (선물형, 변동성 25% 목표, 최대 3배, 비용 0.05%)
B) 실제 ETF로 구현: 목표 레버리지 L을 QQQ(1배)·QLD(2배)·TQQQ(3배)·현금 조합으로 맞춤. 실제 ETF 수익률(없는 기간은 합성),
   목표와 0.25배 이상 차이날 때만 조정, 국내 증권사 수수료 0.1%/회. 주말엔 ETF가 거래 안 되므로 그냥 보유.
C) 눌림목 TQQQ 실제 ETF, 수수료 0.1%
"""
import os, sys, io, contextlib, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    import qld_trading as QT
rq, cash, r2, r3, qqq = QT.rq.fillna(0), QT.cash, QT.r2.fillna(0), QT.r3.fillna(0), QT.qqq
idx = rq.index
d = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data/raw/yahoo/QQQ.json")))
r = d["chart"]["result"][0]; q = r["indicators"]["quote"][0]
raw = pd.DataFrame({"open": q["open"], "close": q["close"]}, index=pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)).dropna()
op, cl = raw.open.reindex(idx), raw.close.reindex(idx)
vol = rq.rolling(20).std() * np.sqrt(252)
Ltarget = (0.25 / vol).clip(upper=3).fillna(0).round(1)
next_gap = pd.Series(idx, index=idx).shift(-1) - pd.Series(idx, index=idx)
fri_like = next_gap.dt.days >= 3            # 다음 거래일까지 주말/연휴가 낀 날

def sim_futures(weekend_flat):
    eq, L_held, out = 1.0, 0.0, []
    for i in range(1, len(idx)):
        t, tp = idx[i], idx[i - 1]
        c = cash.iloc[i]
        if weekend_flat and fri_like.iloc[i - 1] and L_held > 0:
            # 전날(금) 종가에 이미 청산 -> 오늘 시가 재진입: 장중 수익만
            ret_q = cl.iloc[i] / op.iloc[i] - 1
            day = L_held * ret_q - max(L_held - 1, 0) * c + max(1 - L_held, 0) * c - L_held * 0.0005   # 재진입 비용
        else:
            day = L_held * rq.iloc[i] - max(L_held - 1, 0) * c + max(1 - L_held, 0) * c
        newL = Ltarget.iloc[i]
        day -= abs(newL - L_held) * 0.0005
        if weekend_flat and fri_like.iloc[i] and newL > 0:
            day -= newL * 0.0005                                     # 금요일 종가 청산 비용
        eq *= 1 + day
        L_held = newL
        out.append(eq)
    return pd.Series(out, index=idx[1:])

def sim_etf(band=0.25, fee=0.001):
    eq, w, out = 1.0, (0.0, 0.0, 0.0), []          # (QQQ, QLD, TQQQ) 비중
    for i in range(1, len(idx)):
        c = cash.iloc[i]
        day = w[0] * rq.iloc[i] + w[1] * r2.iloc[i] + w[2] * r3.iloc[i] + (1 - sum(w)) * c
        eq *= 1 + day
        L = Ltarget.iloc[i]
        curL = w[0] + 2 * w[1] + 3 * w[2]
        if abs(L - curL) >= band or (L == 0 and curL > 0):
            if L <= 1: nw = (L, 0.0, 0.0)
            elif L <= 2: nw = (2 - L, L - 1, 0.0)
            else: nw = (0.0, 3 - L, L - 2)
            eq *= 1 - fee * sum(abs(a - b) for a, b in zip(nw, w))
            w = nw
        out.append(eq)
    return pd.Series(out, index=idx[1:])

def stat(eq, name, start):
    e = eq[eq.index >= start]; e = e / e.iloc[0]; yrs = len(e) / 252
    yr = e.resample("YE").last().pct_change().fillna(e.resample("YE").last().iloc[0] - 1)
    return dict(시작=start[:4], 전략=name, 연수익=round((e.iloc[-1] ** (1 / yrs) - 1) * 100, 1), 최대낙폭=round((e / e.cummax() - 1).min() * 100),
                최악의해=round(yr.min() * 100), 손실연도=f"{(yr < 0).sum()}/{len(yr)}")

if __name__ == "__main__":
    A_hold, A_flat, B = sim_futures(False), sim_futures(True), sim_etf()
    QT.FEE = 0.001
    rC, posC, trC = QT.dip_buy(QT.r3)
    C = (1 + rC.fillna(0)).cumprod()
    rows = []
    for st in ("2000-01-03", "2010-02-12"):
        rows += [stat(A_hold, "A 선물형 변동성25% 주말 보유", st), stat(A_flat, "A 선물형 변동성25% 주말 정리", st),
                 stat(B, "B ETF조합 변동성25% (수수료0.1%)", st), stat(C, "C 눌림목 TQQQ ETF (수수료0.1%)", st),
                 stat((1 + r2).cumprod(), "(비교) QLD 그냥 보유", st)]
    pd.set_option("display.width", 200)
    print(pd.DataFrame(rows).to_string(index=False))
    turn = Ltarget.diff().abs()
    print(f"\nETF조합 조정 빈도 참고: 목표 레버리지 평균 {Ltarget[Ltarget.index>='2010'].mean():.2f}배")
