"""나스닥 최종 규칙(변동성60% + 250일선 + 하락장 단계별 반등)을 세금까지 넣어 실제 계좌처럼 시뮬레이션 (2018-01-02 ~ 현재)
A) 해외주식 계좌: QQQ·QLD·TQQQ 실제 주수·평균단가(이동평균) 관리, 팔 때 실현손익, 연 250만 공제 후 22%
   - 조정폭(band) 0.25 / 0.5 / 0.75
   - 연말 절세: 손실 난 종목 팔고 바로 다시 사기(손익 상계) + 이익이 250만 미만이면 250만까지 이익 실현 후 재매수(취득가 올리기)
B) 해외선물 계좌: 나스닥 마이크로선물(MNQ, 1계약 = 지수 x 2달러) 정수 계약, 연 250만 공제 후 11%
   - 선물 수익 = 나스닥 수익 - 단기금리(선물 가격에 포함), 예탁금 이자 0 가정(보수적), 계약당 편도 2달러, 분기 롤오버
환율은 1달러 = 1,300원 고정(환차손익 무시). 세금은 매년 말 계좌에서 낸다고 가정.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

S = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/"
FX = 1300.0


def ld(t, adj=True):
    r = json.load(open(S + f"f_{t}.json"))["chart"]["result"][0]
    idx = pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)
    v = r["indicators"]["adjclose"][0]["adjclose"] if adj and "adjclose" in r["indicators"] else r["indicators"]["quote"][0]["close"]
    s = pd.Series(v, index=idx).dropna()
    return s[~s.index.duplicated(keep="last")]


q, q2, q3 = ld("QQQ"), ld("QLD"), ld("TQQQ")
qraw = ld("QQQ", False)
irx = ld("%5EIRX", False)
idx = q.index
P = pd.DataFrame({"QQQ": q, "QLD": q2.reindex(idx), "TQQQ": q3.reindex(idx)})
rq = q.pct_change().fillna(0)
cash = (irx.reindex(idx).ffill() / 100 / 252).fillna(0)
rv = rq.rolling(20).std() * np.sqrt(252)
bear = q < q.rolling(250).mean()
ma5 = q.rolling(5).mean()
disp = q / q.rolling(10).mean() * 100


def reb(thr):
    en, up, n = (bear & (disp < thr)).to_numpy(), (q > ma5).to_numpy(), len(q)
    pos, i = np.zeros(n), 0
    while i < n:
        if en[i]:
            j = i + 1
            while j < n and not up[j] and j - i < 10:
                j += 1
            pos[i:min(j, n)] = 1
            i = j + 1
        else:
            i += 1
    return pd.Series(pos, index=idx)


Lb = np.maximum(np.maximum(reb(96) * 1, reb(94) * 2), reb(92) * 3)
LT = (0.6 / rv).clip(upper=3).where(~bear, Lb).fillna(0).round(1)


def weights(L):
    return (L, 0.0, 0.0) if L <= 1 else ((2 - L, L - 1, 0.0) if L <= 2 else (0.0, 3 - L, L - 2))


def etf_account(start, cap, band, harvest, rate=0.22, ded=2.5e6, fee=0.001):
    ii = idx.get_indexer([pd.Timestamp(start)], method="bfill")[0]
    sh = {k: 0.0 for k in P}
    avg = {k: 0.0 for k in P}
    cashv, realized, taxes, curL, ntr = cap, 0.0, 0.0, 0.0, 0
    hist = []

    def trade(k, dsh, px):
        nonlocal cashv, realized
        if dsh > 0:
            avg[k] = (avg[k] * sh[k] + dsh * px) / (sh[k] + dsh)
        else:
            realized += -dsh * (px - avg[k])
        sh[k] += dsh
        cashv -= dsh * px + abs(dsh * px) * fee

    for i in range(ii, len(idx)):
        d = idx[i]
        px = P.iloc[i]
        if i > ii:
            cashv *= 1 + cash.iloc[i]
        eq = cashv + sum(sh[k] * px[k] for k in P)
        L = LT.iloc[i]
        if abs(L - curL) >= band or (L == 0 and curL > 0) or (i == ii and L > 0):
            w = dict(zip(P.columns, weights(L)))
            for k in sorted(P, key=lambda k: w[k] * eq - sh[k] * px[k]):    # 파는 것 먼저
                dsh = (w[k] * eq - sh[k] * px[k]) / px[k]
                if abs(dsh * px[k]) > 1:
                    trade(k, dsh, px[k])
            curL, ntr = L, ntr + 1
        last_of_year = i == len(idx) - 1 or idx[i + 1].year != d.year
        if last_of_year:
            if harvest:
                for k in P:   # 손실 종목 정리 후 재매수
                    if sh[k] > 0 and px[k] < avg[k]:
                        realized += sh[k] * (px[k] - avg[k])
                        cashv -= 2 * sh[k] * px[k] * fee
                        avg[k] = px[k]
                room = ded - realized   # 250만 공제 남은 만큼 이익 실현(취득가 올리기)
                for k in P:
                    if room <= 0:
                        break
                    g = sh[k] * (px[k] - avg[k])
                    if sh[k] > 0 and g > 0:
                        frac = min(1.0, room / g)
                        realized += g * frac
                        room -= g * frac
                        cashv -= 2 * sh[k] * frac * px[k] * fee
                        avg[k] = avg[k] * (1 - frac) + px[k] * frac
            if i < len(idx) - 1 or True:
                tax = max(realized - ded, 0) * rate
                cashv -= tax
                taxes += tax
                realized = 0.0
            eq = cashv + sum(sh[k] * px[k] for k in P)
            hist.append((d.year, eq))
    unreal = sum(sh[k] * (P.iloc[-1][k] - avg[k]) for k in P)
    eq = cashv + sum(sh[k] * P.iloc[-1][k] for k in P)
    return eq, taxes, ntr, unreal, hist


def fut_account(start, cap, band, rate=0.11, ded=2.5e6, per_side=2.0):
    ii = idx.get_indexer([pd.Timestamp(start)], method="bfill")[0]
    E = cap / FX                     # 달러
    n, pnl_y, taxes, ntr, hist = 0, 0.0, 0.0, 0, []
    curL = 0.0
    for i in range(ii, len(idx)):
        d = idx[i]
        notional_prev = 2 * qraw.iloc[i - 1] * 41.0
        if i > ii and n:
            g = n * notional_prev * (rq.iloc[i] - cash.iloc[i])
            E += g
            pnl_y += g
            if d.month in (3, 6, 9, 12) and 14 <= d.day <= 20 and d.weekday() == 4:     # 분기 롤오버 근처 금요일
                c = 2 * n * per_side
                E -= c
                pnl_y -= c
        notional = 2 * qraw.iloc[i] * 41.0
        L = LT.iloc[i]
        if abs(L - curL) >= band or (L == 0 and curL > 0):
            tgt = int(round(L * E / notional))
            if tgt != n:
                c = abs(tgt - n) * per_side
                E -= c
                pnl_y -= c
                n = tgt
                ntr += 1
            curL = L
        if i == len(idx) - 1 or idx[i + 1].year != d.year:
            tax = max(pnl_y * FX - ded, 0) * rate / FX
            E -= tax
            taxes += tax
            pnl_y = 0.0
            hist.append((d.year, E * FX))
    return E * FX, taxes * FX, ntr, hist


if __name__ == "__main__":
    start = "2018-01-02"
    print("기간", start, "~", idx[-1].date())
    for cap in (1e7, 1e8, 3e8):
        print(f"\n=== 시작 {cap / 1e4:,.0f}만원 ===")
        e0, *_ = etf_account(start, cap, 0.25, False, rate=0.0)
        print(f"  (세금 없다면) ETF: {e0:,.0f}원")
        for band in (0.25, 0.5, 0.75):
            for hv in (False, True):
                eq, tax, ntr, unreal, hist = etf_account(start, cap, band, hv)
                print(f"  ETF 조정폭{band} {'연말절세O' if hv else '연말절세X'}: 세후 {eq:,.0f}원 (낸 세금 {tax:,.0f}원, 조정 {ntr}번, 미실현이익 {unreal:,.0f}원)")
        for band in (0.25, 0.5):
            eq, tax, ntr, hist = fut_account(start, cap, band)
            print(f"  선물(MNQ) 조정폭{band}: 세후 {eq:,.0f}원 (낸 세금 {tax:,.0f}원, 조정 {ntr}번)")
