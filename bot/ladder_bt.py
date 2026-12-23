"""주문표(LOC 사다리 + 지정가) 실행 그대로 백테스트.
1단계(병렬): 매일 '전날까지 데이터'로 엔진 목표 비중을 내일 QQQ 종가 P별로 계산해 저장
2단계(순서대로): 실제 보유 기준으로 단조 계단 주문표 생성 -> 다음날 실제 종가·고가로 체결 -> 계좌 갱신
"""
import os
import pickle
import sys
import warnings
from multiprocessing import Pool

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
HOME = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HOME)
sys.path.insert(0, os.path.join(os.path.dirname(HOME), "src"))
import final_engine as E  # noqa: E402
import nasdaq_bot as NB  # noqa: E402

OUT = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/ladder_grids.pkl"
M = None


def init():
    global M
    M = E.market("NDX")


def grid_for_day(k):
    """k: '오늘'(체결일) 인덱스. k-1까지 데이터로 목표 계산"""
    mp = NB.window(NB.slice_market(M, k))
    _, ib = E.run(mp, **NB.PARAMS)
    q_adj = float(mp["P"].iloc[-1])
    cache = {}

    def tgt(x):
        key = round(x, 6)
        if key not in cache:
            _, info = E.run(NB.append_day(mp, q_adj * (1 + x), q_adj), **NB.PARAMS)
            tw, pw = NB.weights(info["final"])
            cache[key] = (round(tw, 4), round(pw, 4))
        return cache[key]
    xs = sorted(set([x / 1000 for x in range(-200, 201, 5)] + [-1e-5, 1e-5]))
    for x in xs:
        tgt(x)
    for a, b in zip(xs[:-1], xs[1:]):
        if cache[round(a, 6)] != cache[round(b, 6)]:
            lo, hi = a, b
            for _ in range(5):
                mid = (lo + hi) / 2
                if tgt(mid) == cache[round(a, 6)]:
                    lo = mid
                else:
                    hi = mid
    f = ib["final"]
    mod = f["mod"]
    return k, dict(x=np.array(sorted(cache)), tw=np.array([cache[c][0] for c in sorted(cache)]), pw=np.array([cache[c][1] for c in sorted(cache)]),
                   rv=float(f["rv"]), mod=mod, tv_last=float(f["tv_last"]), S4=float(f["S4"]), q_adj=q_adj, curL=float(f["curL"]))


def pava_dec(y, w):
    return NB._pava_dec(y, w)


def simulate(grids, m, start, fee=0.001, eq0=15000.0):
    idx = m["idx"]
    q = NB.raw_close("QQQ").reindex(idx)
    t3 = NB.raw_close("TQQQ").reindex(idx)
    ps = NB.raw_close("PSQ").reindex(idx)
    ks = sorted(k for k in grids if idx[k] >= pd.Timestamp(start))
    cash, ht, hp = eq0, 0.0, 0.0
    hist, n_orders, n_days_orders = [], 0, 0
    for k in ks:
        g = grids[k]
        q0, t0, s0 = float(q.close.iloc[k - 1]), float(t3.close.iloc[k - 1]), float(ps.close.iloc[k - 1])
        eqv = cash + ht * t0 + hp * s0
        x = g["x"]
        Pq = q0 * (1 + x)
        T = t0 * (1 + 3 * x)
        S = s0 * (1 - x)
        eqP = cash + ht * T + hp * S
        yt = g["tw"] * eqP / T
        yp = g["pw"] * eqP / S
        sig = max(g["rv"], 0.12) / np.sqrt(252)
        w = (np.exp(-0.5 * (x / sig) ** 2) + 1e-6) * np.gradient(x)
        st = np.floor(pava_dec(yt, w))
        sp = np.floor(pava_dec(yp[::-1], w[::-1])[::-1])
        orders = []   # (tk, side, qty, limit)
        for i in range(len(x) - 1):
            mid = (x[i] + x[i + 1]) / 2
            Tm, Sm = t0 * (1 + 3 * mid), s0 * (1 - mid)
            if st[i] != st[i + 1]:
                hi_, lo_ = st[i], st[i + 1]
                if lo_ >= ht:
                    orders.append(("T", "B", hi_ - lo_, Tm))
                elif hi_ <= ht:
                    orders.append(("T", "S", hi_ - lo_, Tm))
                else:
                    orders.append(("T", "B", hi_ - ht, Tm))
                    orders.append(("T", "S", ht - lo_, Tm))
            if sp[i] != sp[i + 1]:
                hi_, lo_ = sp[i + 1], sp[i]
                if lo_ >= hp:
                    orders.append(("P", "B", hi_ - lo_, Sm))
                elif hi_ <= hp:
                    orders.append(("P", "S", hi_ - lo_, Sm))
                else:
                    orders.append(("P", "B", hi_ - hp, Sm))
                    orders.append(("P", "S", hp - lo_, Sm))
        # 현재 보유와 '종가가 그대로일 때' 계단 값의 차이(어긋남) -> 무조건 맞추는 주문 대신 계단이 알아서 처리
        orders = [o for o in orders if o[2] > 0]
        # 주문 가능 금액
        used = 0.0
        ok = []
        for o in sorted(orders, key=lambda o: abs(o[3] / (t0 if o[0] == "T" else s0) - 1)):
            if o[1] == "B":
                qmax = int(max(cash - used, 0) // o[3])
                qq = min(o[2], qmax)
                if qq <= 0:
                    continue
                used += qq * o[3]
                o = (o[0], o[1], qq, o[3])
            ok.append(o)
        # RSI 매매 지정가 매도 (엔진 상태 기준)
        lim = None
        mod = g["mod"]
        if mod is not None:
            avg_raw = mod["avg_tv"] * t0 / g["tv_last"]
            lvl_raw = g["S4"] / 4 * q0 / g["q_adj"]
            t5 = t0 * (1 + 3 * (lvl_raw / q0 - 1))
            tp7 = avg_raw * 1.07
            lim_px = min(tp7, t5) if t5 >= avg_raw * 1.03 else tp7
            Lm = g["curL"]
            modL = 3 * mod["nb"] / 2 * mod["part"]
            ex = max(modL - max(Lm, 0), 0) / 3
            if Lm < 0:
                ex = min(ex, 1 + Lm)
            lim = (min(int(ex * eqv / t0), ht), lim_px)
        # 체결: 장중 지정가 먼저, 그 다음 종가 LOC
        T1, S1, TH = float(t3.close.iloc[k]), float(ps.close.iloc[k]), float(t3.high.iloc[k])
        if lim and lim[0] > 0 and TH >= lim[1]:
            ht -= lim[0]
            cash += lim[0] * lim[1] * (1 - fee)
        for tk, side, qq, lp in ok:
            px = T1 if tk == "T" else S1
            if side == "B" and px <= lp:
                cash -= qq * px * (1 + fee)
                if tk == "T":
                    ht += qq
                else:
                    hp += qq
            if side == "S" and px >= lp:
                have = ht if tk == "T" else hp
                qq = min(qq, have)
                cash += qq * px * (1 - fee)
                if tk == "T":
                    ht -= qq
                else:
                    hp -= qq
        n_orders += len(ok)
        n_days_orders += bool(ok)
        hist.append((idx[k], cash + ht * T1 + hp * S1, ht, hp, cash))
    h = pd.DataFrame(hist, columns=["d", "eq", "tq", "psq", "cash"]).set_index("d")
    return h, n_orders, n_days_orders


if __name__ == "__main__":
    start = sys.argv[1] if len(sys.argv) > 1 else "2018-01-02"
    init()
    idx = M["idx"]
    ks = [k for k in range(len(idx)) if idx[k] >= pd.Timestamp(start)]
    if os.path.exists(OUT):
        grids = pickle.load(open(OUT, "rb"))
    else:
        grids = {}
    todo = [k for k in ks if k not in grids]
    print("계산할 날", len(todo), flush=True)
    with Pool(4, initializer=init) as pool:
        for i, (k, g) in enumerate(pool.imap_unordered(grid_for_day, todo, chunksize=8)):
            grids[k] = g
            if i % 200 == 0:
                print("진행", i, flush=True)
                pickle.dump(grids, open(OUT, "wb"))
    pickle.dump(grids, open(OUT, "wb"))
    h, no, nd = simulate(grids, M, start)
    eq_engine, _ = E.run(M, **NB.PARAMS, cash_interest=False)
    e = eq_engine[eq_engine.index >= h.index[0]]
    e = e / e.iloc[0] * 15000
    for lab, s in (("주문표 실행", h.eq), ("엔진(이상적)", e)):
        x = s / s.iloc[0]
        yrs = (x.index[-1] - x.index[0]).days / 365.25
        print(f"{lab}: 연 {(x.iloc[-1] ** (1 / yrs) - 1) * 100:.1f}% / 최대낙폭 {(x / x.cummax() - 1).min() * 100:.0f}% / 최종 ${s.iloc[-1]:,.0f}")
    yrs = (h.index[-1] - h.index[0]).days / 365.25
    print(f"주문 수: 하루 평균 {no / len(h):.1f}개, 주문 있는 날 {nd / len(h) * 100:.0f}%")
    ye = pd.DataFrame({"주문표": h.eq.resample("YE").last().pct_change(), "엔진": e.resample("YE").last().pct_change()}) * 100
    print(ye.round(1).to_string())
    h.to_csv("/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/ladder_bt.csv")
