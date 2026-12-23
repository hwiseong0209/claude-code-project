"""실행 백테스트: 봇 함수(build_orders·apply_fills)를 그대로 매일 돌림. 격자는 exec_grids.py(봇 grid_targets)로 계산한 것.
mode="real": 실제 주가(분할 전 가격)·실제 주식 수, 분할일엔 그 종목 주문 미체결(봇과 같은 처리)
mode="adj" : 야후 분할수정 가격 그대로(봇을 로컬 데이터로 돌린 것과 비트 단위 동일해야 함 -> 리플레이 검증용)"""
import os, sys, glob, json, pickle, warnings
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import numpy as np, pandas as pd
import nasdaq_bot as NB, final_engine as E


def load_grids(d):
    G = {}
    for f in sorted(glob.glob(os.path.join(d, "g_*.pkl"))):
        G.update(pickle.load(open(f, "rb")))
    return {pd.Timestamp(k): v for k, v in G.items()}


def split_factors(t, idx):
    r = json.load(open(os.path.join(E.Y, f"{t}.json")))["chart"]["result"][0]
    ev = r.get("events", {}).get("splits", {})
    sp = sorted((pd.Timestamp(pd.to_datetime(int(k), unit="s").date()), v["numerator"] / v["denominator"]) for k, v in ev.items())
    fac = pd.Series(1.0, index=idx)
    for d, rr in sp:
        fac[idx < d] *= rr            # 분할 전 실제 가격 = 수정가 x 비율
    return fac, {d: rr for d, rr in sp}


def _band(P, lo=20.0, hi=200.0):
    """합성 가격을 실제 ETF처럼 $20~200 안에 두는 가상 4:1 분할/병합. 반환: 가격, {날짜: 보유 배수}"""
    f, out, ev = 1.0, np.empty(len(P)), {}
    for i, v in enumerate(P.to_numpy()):
        r = 1.0
        while v / f > hi:
            f *= 4.0
            r *= 4.0
        while v / f < lo:
            f /= 4.0
            r /= 4.0
        if r != 1.0 and i > 0:
            ev[P.index[i]] = r
        out[i] = v / f
    return pd.Series(out, index=P.index), ev


def prices(idx, mode):
    if mode == "syn":           # 2010년 이전용: 엔진의 합성 3배·인버스 수익률(상장 이후는 실제 수익률) + 가상 분할로 실제 같은 주가대
        m = E.market("NDX")
        q = NB.raw_close("QQQ").reindex(idx).close
        T, eT = _band(pd.Series(np.cumprod(1 + m["r3"].to_numpy()) * 50.0, index=idx))
        S, eS = _band(pd.Series(np.cumprod(1 + m["ri"].to_numpy()) * 50.0, index=idx))
        return q, T, S, {"TQQQ": eT, NB.SHORT: eS, "synthetic": True}
    q, t3, ps = (NB.raw_close(t).reindex(idx) for t in ("QQQ", "TQQQ", NB.SHORT))
    T, S = t3.close.copy(), ps.close.copy()
    spl = {"TQQQ": {}, NB.SHORT: {}}
    if mode == "real":
        fT, spl["TQQQ"] = split_factors("TQQQ", idx)
        fS, spl[NB.SHORT] = split_factors(NB.SHORT, idx)
        T, S = T * fT, S * fS
    return q.close, T, S, spl


def simulate(G, idx, mode="real", cash0=14000.0, start=None, end=None, frac=NB.FRAC, force_mult=NB.FORCE, sides="both",
             fee=NB.FEE, sec=NB.SEC, keep_orders=False, **kw):
    Q, T, S, spl = prices(idx, mode)
    days = [d for d in idx if d in G and (start is None or d >= pd.Timestamp(start)) and (end is None or d <= pd.Timestamp(end))]
    ht = hp = 0.0
    cash = cash0
    rows, tickets = [], {}
    pos = {d: i for i, d in enumerate(idx)}
    for B in days:
        g = G[B]
        q0, t0, s0 = float(Q[B]), float(T[B]), float(S[B])
        orders = NB.build_orders(g, ht, hp, cash, q0, t0, s0, frac=frac, force_mult=force_mult, sides=sides, fee=fee, **kw)
        if keep_orders:
            tickets[B] = (ht, hp, cash, orders)
        k = pos[B] + 1
        if k >= len(idx):
            break
        N = idx[k]
        if pd.isna(T[N]) or pd.isna(S[N]):
            break
        skip = set()
        for sym, key in (("TQQQ", "ht"), ("PSQ", "hp")):
            if N in spl[sym]:
                r = spl[sym][N]
                if key == "ht":
                    ht = float(round(ht * r))
                else:
                    hp = float(round(hp * r))
                if spl.get("synthetic"):    # 가상 분할: 주문도 같은 배율로 환산(실제 분할 처리와 섞지 않음)
                    orders = [(o[0], o[1], int(o[2] * r), o[3] / r, o[4]) if o[0] == sym else o for o in orders]
                else:
                    skip.add(sym)
        both = {tk: any(o[0] == tk and "매수" in o[1] for o in orders) and any(o[0] == tk and "매도" in o[1] for o in orders) for tk in ("TQQQ", "PSQ")}
        ht, hp, cash, fills = NB.apply_fills([o for o in orders if o[0] not in skip], ht, hp, cash, float(T[N]), float(S[N]), fee=fee, sec=sec)
        eq = cash + ht * float(T[N]) + hp * float(S[N])
        twN, pwN = (NB.weights(G[N]["final"]) if N in G else (np.nan, np.nan))
        rows.append(dict(date=N, eq=eq, ht=ht, hp=hp, cash=cash, wT=ht * float(T[N]) / eq, wP=hp * float(S[N]) / eq,
                         twE=twN, pwE=pwN, n_ord=len(orders), n_fill=len(fills), bothT=both["TQQQ"], bothP=both["PSQ"],
                         cash_neg=cash < -1e-6))
    df = pd.DataFrame(rows).set_index("date")
    return (df, tickets) if keep_orders else df


def stats(eq, start=None, end=None):
    e = eq[(eq.index >= pd.Timestamp(start)) if start else slice(None)]
    if end:
        e = e[e.index <= pd.Timestamp(end)]
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    cagr = (e.iloc[-1] / e.iloc[0]) ** (1 / yrs) - 1
    mdd = (e / e.cummax() - 1).min()
    return cagr * 100, mdd * 100


if __name__ == "__main__":
    gd = sys.argv[1]
    G = load_grids(gd)
    m = E.market("NDX")
    idx = m["idx"]
    print("grids", len(G), min(G).date(), max(G).date())
    df = simulate(G, idx, "real")
    df.to_pickle(os.path.join(gd, "..", "exec_real.pkl"))
    for a in ("2010-02-12", "2014-01-02", "2018-01-02", "2020-01-02", "2022-01-03"):
        c, d = stats(df["eq"], a)
        print(f"{a[:4]}~: 연 {c:.1f}% 낙폭 {d:.0f}%")


# ------------------------------------------------------------------ v7: 나스닥 + SOXL (봇의 make_ticket·apply_ticket 그대로)
def soxl_data(idx, mode):
    so = NB.raw_ohlc("SOXL").reindex(idx)
    spl = {}
    if mode == "real":
        fac, spl = split_factors("SOXL", idx)
        so = so.mul(fac, axis=0)
    xa = NB.adj_close("SOXX")
    up = xa.diff().clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    dn = (-xa.diff().clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    return so, xa, up, dn, spl


def simulate7(G, idx, mode="real", cash0=14000.0, start=None, end=None, keep=False, cfg=None):
    cfg = cfg or NB.SOXL_CFG
    Q, T, S, spl = prices(idx, mode)
    so, xa, xup, xdn, splS = soxl_data(idx, mode)
    days = [d for d in idx if d in G and (start is None or d >= pd.Timestamp(start)) and (end is None or d <= pd.Timestamp(end))]
    pos = {d: i for i, d in enumerate(idx)}
    ht = hp = hs = 0.0
    cash = cash0
    sx = NB.new_sx()
    rows, tickets, trades = [], {}, []
    for B in days:
        q0, t0, s0 = float(Q[B]), float(T[B]), float(S[B])
        c0 = float(so.close[B]) if not pd.isna(so.close[B]) else 0.0
        xs = (float(xa[B]), float(xup[B]), float(xdn[B])) if B in xa.index else None
        orders, sorders, budget = NB.make_ticket(G[B], ht, hp, cash, hs, sx, q0, t0, s0, c0, xs, cfg=cfg)
        tk = dict(orders=orders, soxl=sorders, budget=budget)
        if keep:
            tickets[B] = (ht, hp, cash, hs, dict(sx), orders, sorders, budget)
        k = pos[B] + 1
        if k >= len(idx):
            break
        N = idx[k]
        if pd.isna(T[N]) or pd.isna(S[N]):
            break
        skip = set()
        for sym in ("TQQQ", NB.SHORT):
            if N in spl[sym]:
                r = spl[sym][N]
                if sym == "TQQQ":
                    ht = float(round(ht * r))
                else:
                    hp = float(round(hp * r))
                if spl.get("synthetic"):
                    tk["orders"] = [(o[0], o[1], int(o[2] * r), o[3] / r, o[4]) if o[0] == sym else o for o in tk["orders"]]
                else:
                    skip.add(sym)
        if N in splS:
            r = splS[N]
            hs = float(round(hs * r))
            sx = dict(sx, avg=sx["avg"] / r)
            skip.add("SOXL")
        O1, H1, C1 = (float(so.open[N]), float(so.high[N]), float(so.close[N])) if not pd.isna(so.close[N]) else (np.nan, np.nan, np.nan)
        hs_before, sx_before = hs, dict(sx)
        ht, hp, cash, hs, sx, fills = NB.apply_ticket(tk, ht, hp, cash, hs, sx, float(T[N]), float(S[N]), O1, H1, C1, N, skip=skip)
        for f in fills:
            if f[0] == "SOXL" and "매도" in f[1]:
                trades.append((sx_before["t0"], N, f[3] / sx_before["avg"] - 1, sx_before["k"]))
        eq = cash + ht * float(T[N]) + hp * float(S[N]) + (hs * C1 if hs > 0 else 0.0)
        rows.append(dict(date=N, eq=eq, ht=ht, hp=hp, hs=hs, cash=cash, wS=(hs * C1 / eq if hs > 0 else 0.0)))
    df = pd.DataFrame(rows).set_index("date")
    tr = pd.DataFrame(trades, columns=["in", "out", "ret", "k"])
    return (df, tr, tickets) if keep else (df, tr)
