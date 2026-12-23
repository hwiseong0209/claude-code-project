"""다음 거래일 신호표: 지금 상태 + QQQ 종가별 목표 비중 + LOC 주문표 (가상계좌 기준)"""
import copy
import json
import os
import sys
import urllib.request

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import final_engine as E  # noqa: E402

PARAMS = dict(instr="tqqq_cash", exec_mode="loc_only", dist_lag=1)


def raw_last(t):
    r = (E.LOADER(t) if E.LOADER else json.load(open(os.path.join(E.Y, f"{t}.json"))))["chart"]["result"][0]
    c = pd.Series(r["indicators"]["quote"][0]["close"], index=pd.to_datetime(r["timestamp"], unit="s")).dropna()
    return float(c.iloc[-1])


def append_day(m, P_raw, raw_q_last):
    """다음 거래일 QQQ 종가가 P_raw 라고 가정한 하루를 붙인 시장 데이터"""
    m2 = dict(m)
    nxt = m["idx"][-1] + pd.offsets.BDay(1)
    idx = m["idx"].append(pd.DatetimeIndex([nxt]))
    f = m["P"].iloc[-1] / raw_q_last
    Pa = P_raw * f
    r1 = Pa / m["P"].iloc[-1] - 1
    c = m["cash"].iloc[-1]
    add = dict(P=Pa, H=Pa, L=Pa, r1=r1, r2=2 * r1 - c, r3=3 * r1 - 2 * c - 0.0095 / 252, ri=-r1 + c - 0.0145 / 252,
               hi3=1.0, lo3=1.0, dist_c=m["dist_c"].iloc[-1], dist_v=m["dist_v"].iloc[-1], cash=c)
    for k, v in add.items():
        m2[k] = pd.concat([m[k], pd.Series([v], index=[nxt])])
    m2["idx"] = idx
    return m2


def weights(final, alloc=1.0):
    L = final["curL"]
    modL = 0.0 if final["mod"] is None else 3 * alloc * final["mod"]["nb"] / 2 * final["mod"]["part"]
    if L >= 0:
        return max(L, modL) / 3, 0.0
    return min(modL / 3, 1 + L), -L


def evaluate(m, P_raw, raw_q_last, eq0):
    eq, info = E.run(append_day(m, P_raw, raw_q_last), **PARAMS)
    tw, pw = weights(info["final"])
    return tw, pw, info["final"]["eq"] / eq0, info["final"]


def ladder(m, cap_usd, hold_tq, hold_psq, raw):
    """QQQ 종가 구간별 목표 주식 수 -> LOC 주문"""
    q0, t0, s0 = raw["QQQ"], raw["TQQQ"], raw["PSQ"]
    eqb, infob = E.run(m, **PARAMS)
    eq0 = infob["final"]["eq"]
    T = lambda P: t0 * (1 + 3 * (P / q0 - 1))   # noqa: E731
    S = lambda P: s0 * (1 - (P / q0 - 1))       # noqa: E731
    cache = {}

    def target(P):
        key = round(P, 2)
        if key not in cache:
            tw, pw, g, fin = evaluate(m, P, q0, eq0)
            eqv = cap_usd * g
            cache[key] = (int(tw * eqv / T(P)), int(pw * eqv / S(P)), fin)
        return cache[key]

    grid = [q0 * (1 + x / 1000) for x in range(-120, 85, 5)]
    pts = sorted(set(round(p, 2) for p in grid))
    # 바뀌는 지점 정밀하게
    for a, b in zip(pts[:-1], pts[1:]):
        ta, tb = target(a)[:2], target(b)[:2]
        if ta != tb:
            lo, hi = a, b
            for _ in range(7):
                mid = (lo + hi) / 2
                if target(mid)[:2] == ta:
                    lo = mid
                else:
                    hi = mid
            target(lo), target(hi)
    keys = sorted(cache)
    orders = []
    # 아래쪽(QQQ 하락): TQQQ 매수(누적 증가) / PSQ 매도(누적 감소)
    cum_t, cum_s = hold_tq, hold_psq
    for P in sorted([k for k in keys if k < q0], reverse=True):
        tt, ts, _ = cache[P]
        if tt > cum_t:
            orders.append(("TQQQ", "LOC 매수", tt - cum_t, np.floor(T(P) * 100) / 100, f"QQQ 종가 {P:.2f} 이하"))
            cum_t = tt
        if ts < cum_s:
            orders.append(("PSQ", "LOC 매도", cum_s - ts, np.ceil(S(P) * 100) / 100, f"QQQ 종가 {P:.2f} 이하"))
            cum_s = ts
    cum_t, cum_s = hold_tq, hold_psq
    for P in sorted([k for k in keys if k > q0]):
        tt, ts, _ = cache[P]
        if tt < cum_t:
            orders.append(("TQQQ", "LOC 매도", cum_t - tt, np.ceil(T(P) * 100) / 100, f"QQQ 종가 {P:.2f} 이상"))
            cum_t = tt
        if ts > cum_s:
            orders.append(("PSQ", "LOC 매수", ts - cum_s, np.floor(S(P) * 100) / 100, f"QQQ 종가 {P:.2f} 이상"))
            cum_s = ts
    table = [(P, cache[P][0], cache[P][1]) for P in keys]
    return orders, table, infob


if __name__ == "__main__":
    m = E.market("NDX")
    raw = {t: raw_last(t) for t in ("QQQ", "TQQQ", "PSQ")}
    try:
        fx = raw_last("KRW%3DX")
    except Exception:  # noqa: BLE001
        fx = 1390.0
    cap = 2e7 / fx
    eqb, infob = E.run(m, **PARAMS)
    fin, ind = infob["final"], infob["ind"]
    tw, pw = weights(fin)
    dcnt = None
    print(f"기준: {m['idx'][-1].date()} 종가 | 환율 {fx:,.0f}원 | 가상계좌 2,000만원 = ${cap:,.0f}")
    print(f"QQQ {raw['QQQ']:.2f} / 250일선 {E.market and (m['P'].rolling(250).mean().iloc[-1] * raw['QQQ'] / m['P'].iloc[-1]):.2f} / 20일 변동성 {fin['rv'] * 100:.0f}% / 10일 이격도 {fin['disp']:.1f} / RSI {fin['rsi']:.1f} / 분배일 6일+ {fin['dist']} / 하락장 {fin['bear']}")
    print(f"전략 목표: TQQQ {tw * 100:.0f}% / PSQ {pw * 100:.0f}% / 현금 {(1 - tw - pw) * 100:.0f}% | TQQQ ${raw['TQQQ']:.2f} PSQ ${raw['PSQ']:.2f}")
    for label, ht, hp in (("현금으로 새로 시작", 0, 0), ("전략대로 이미 보유 중", int(tw * cap / raw["TQQQ"]), int(pw * cap / raw["PSQ"]))):
        orders, table, _ = ladder(m, cap, ht, hp, raw)
        print(f"\n[{label}] 보유 TQQQ {ht}주 / PSQ {hp}주")
        for o in orders:
            print("  ", o)
        if label.startswith("현금"):
            print("  QQQ 종가별 목표 (TQQQ주, PSQ주):", [(round(P, 1), a, b) for P, a, b in table[::2]])


def group_orders(orders, width=0.015, q0=None):
    """잘게 나뉜 LOC 주문을 QQQ 가격 폭 width 단위로 묶기. 묶음 지정가 = 묶음 가운데 주문 가격"""
    out = []
    for (tk, side) in sorted(set((o[0], o[1]) for o in orders), key=lambda x: (x[0], x[1])):
        os_ = [o for o in orders if o[0] == tk and o[1] == side]
        os_.sort(key=lambda o: -float(o[4].split()[2]) if "이하" in o[4] else float(o[4].split()[2]))
        grp = []
        for o in os_:
            qq = float(o[4].split()[2])
            if grp and abs(qq / float(grp[0][4].split()[2]) - 1) > width:
                out.append(_merge(grp))
                grp = []
            grp.append(o)
        if grp:
            out.append(_merge(grp))
    return out


def _merge(grp):
    mid = grp[len(grp) // 2]
    return (mid[0], mid[1], sum(o[2] for o in grp), mid[3], mid[4])
