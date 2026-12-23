"""v11 실행 백테스트: v10(+산타) 나스닥 계단 + 남는 현금 TMF(장기채 추세) + 반도체 강세 때 SOXL 기본 비중 + SOXL RSI 이벤트
토스 규칙: LOC 매수는 주문할 때 지정가x수량만큼 현금 묶임 -> 오늘 밤 계단이 최대로 쓸 현금은 남기고 나머지만 TMF"""
import os, sys, json, warnings
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import numpy as np, pandas as pd
import nasdaq_bot as NB, exec_bt as X, final_engine as E

V11 = dict(tmf_k=None, tmf=True, tmf_ma=200, tmf_snap=0.03, tmf_buf=0.02, tmf_lim=(1.15, 0.85), core=True, core_share=1 / 3, core_snap=0.05, core_lim=(1.30, 0.70))


def series(t, idx, adj=False, mode="real"):
    if adj:
        s = NB.adj_close(t)
    else:
        s = NB.raw_close(t).close
    s = s.reindex(s.index.union(idx)).ffill().reindex(idx)
    if mode == "real" and not adj:
        fac, spl = X.split_factors(t, idx)
        return s * fac, spl
    return s, {}


def signals(idx, cfg):
    tlt = NB.adj_close("TLT"); tlt = tlt.reindex(tlt.index.union(idx)).ffill().reindex(idx)
    trend = (tlt > tlt.rolling(cfg["tmf_ma"]).mean()).fillna(False)
    sx = NB.adj_close("SOXX"); sx = sx.reindex(sx.index.union(idx)).ffill().reindex(idx)
    qa = E.market("NDX")["P"].reindex(idx)
    semis = ((sx > sx.rolling(200).mean()) & ((sx / qa) > (sx / qa).rolling(100).mean())).fillna(False)
    return trend, semis


def simulate11(G, idx, mode="real", cash0=14000.0, start=None, end=None, cfg=None, scfg=None, keep=False):
    cfg = dict(V11, **(cfg or {}))
    scfg = scfg or NB.SOXL_CFG
    Q, T, S, spl = X.prices(idx, mode)
    so, xa, xup, xdn, splS = X.soxl_data(idx, mode)
    M_, splM = series("TMF", idx, mode=mode)
    trend, semis = signals(idx, cfg)
    days = [d for d in idx if d in G and (start is None or d >= pd.Timestamp(start)) and (end is None or d <= pd.Timestamp(end))]
    pos = {d: i for i, d in enumerate(idx)}
    ht = hp = hs = hc = hm = 0.0
    cash = cash0
    sx = NB.new_sx()
    rows, trades, tickets = [], [], {}
    for B in days:
        g = G[B]
        q0, t0, s0 = float(Q[B]), float(T[B]), float(S[B])
        c0 = float(so.close[B]) if not pd.isna(so.close[B]) else 0.0
        m0 = float(M_[B]) if not pd.isna(M_[B]) else 0.0
        xs = (float(xa[B]), float(xup[B]), float(xdn[B])) if B in xa.index else None
        core_on = cfg["core"] and bool(semis[B]) and c0 > 0
        other = hc * c0 + hm * m0
        g2 = dict(g, tw=g["tw"] * (1 - cfg["core_share"])) if core_on else g
        orders = NB.build_orders(g2, ht, hp, cash, q0, t0, s0, other=other)
        full = NB.build_orders(g2, ht, hp, cash, q0, t0, s0, other=other, cashcap=False)
        k_ = cfg["tmf_k"]
        need = sum(o[2] * o[3] * (1 + NB.FEE) for o in full if "매수" in o[1] and (k_ is None or o[4] is None or abs(o[4] / q0 - 1) <= k_))
        res = sum(o[2] * o[3] * (1 + NB.FEE) for o in orders if "매수" in o[1])
        eqv = cash + ht * t0 + hp * s0 + other
        # SOXL 기본 비중 (반도체 강세일 때 TQQQ 목표의 1/3 몫)
        core = None
        if c0 > 0:
            i0 = int(np.argmin(np.abs(g["x"])))
            tgt = int(cfg["core_share"] * float(g["tw"][i0]) * eqv / c0) if core_on else 0
            d = tgt - hc
            if (core_on and abs(d) * c0 >= cfg["core_snap"] * eqv) or (not core_on and hc > 0):
                if d > 0:
                    lim = c0 * cfg["core_lim"][0]
                    d = min(d, int(max(cash - res, 0) // (lim * (1 + NB.FEE))))
                    if d > 0:
                        core = ("매수", int(d), lim); res += d * lim * (1 + NB.FEE)
                elif d < 0:
                    core = ("매도", int(-d), c0 * cfg["core_lim"][1])
        # SOXL RSI 이벤트 (남은 현금)
        tot = cash + ht * t0 + hp * s0 + (hs * c0 if hs > 0 else 0.0)
        so_orders, sres, budget = NB.soxl_ticket(sx, hs, max(cash - res, 0.0), tot, c0, xs, scfg)
        res += sres
        # TMF (장기채 추세일 때만, 오늘 밤 계단이 최대로 쓸 현금은 남김)
        tmf = None
        if cfg["tmf"] and m0 > 0:
            liquid = cash + hm * m0
            tgt_v = max(0.0, liquid - max(need, res - (sres if cfg["tmf_k"] is not None else 0.0)) - cfg["tmf_buf"] * eqv) if bool(trend[B]) else 0.0
            dv = tgt_v - hm * m0
            if (abs(dv) >= cfg["tmf_snap"] * eqv) or (tgt_v == 0 and hm > 0):
                if dv > 0:
                    lim = m0 * cfg["tmf_lim"][0]
                    n = int(min(dv, max(cash - res, 0)) // (lim * (1 + NB.FEE)))
                    if n > 0:
                        tmf = ("매수", n, lim); res += n * lim * (1 + NB.FEE)
                else:
                    n = int(min(hm, np.ceil(-dv / m0)))
                    if n > 0:
                        tmf = ("매도", n, m0 * cfg["tmf_lim"][1])
        if keep:
            tickets[B] = (ht, hp, cash, hs, hc, hm, dict(sx), orders, so_orders, core, tmf)
        k = pos[B] + 1
        if k >= len(idx):
            break
        N = idx[k]
        if pd.isna(T[N]) or pd.isna(S[N]):
            break
        skip = set()
        for sym in ("TQQQ", "PSQ"):
            if N in spl[sym]:
                r = spl[sym][N]
                if sym == "TQQQ":
                    ht = float(round(ht * r))
                else:
                    hp = float(round(hp * r))
                if spl.get("synthetic"):
                    orders = [(o[0], o[1], int(o[2] * r), o[3] / r, o[4]) if o[0] == sym else o for o in orders]
                else:
                    skip.add(sym)
        if N in splS:
            r = splS[N]; hs = float(round(hs * r)); hc = float(round(hc * r)); sx = dict(sx, avg=sx["avg"] / r); skip.add("SOXL")
        if N in splM:
            hm = float(round(hm * splM[N])); skip.add("TMF")
        O1, H1, C1 = (float(so.open[N]), float(so.high[N]), float(so.close[N])) if not pd.isna(so.close[N]) else (np.nan, np.nan, np.nan)
        M1 = float(M_[N]) if not pd.isna(M_[N]) else np.nan
        tk = dict(orders=orders, soxl=so_orders, budget=budget)
        sx_before = dict(sx)
        ht, hp, cash, hs, sx, fills = NB.apply_ticket(tk, ht, hp, cash, hs, sx, float(T[N]), float(S[N]), O1, H1, C1, N, skip=skip)
        for f in fills:
            if f[0] == "SOXL" and "매도" in f[1]:
                trades.append((sx_before["t0"], N, f[3] / sx_before["avg"] - 1, sx_before["k"]))
        if core and "SOXL" not in skip and C1 == C1:
            side, n, lim = core
            if side == "매수" and C1 <= lim and n * C1 * (1 + NB.FEE) <= cash + 1e-6:
                cash -= n * C1 * (1 + NB.FEE); hc += n
            elif side == "매도" and C1 >= lim:
                n = min(n, hc); cash += n * C1 * (1 - NB.FEE - NB.SEC); hc -= n
        if tmf and "TMF" not in skip and M1 == M1:
            side, n, lim = tmf
            if side == "매수" and M1 <= lim and n * M1 * (1 + NB.FEE) <= cash + 1e-6:
                cash -= n * M1 * (1 + NB.FEE); hm += n
            elif side == "매도" and M1 >= lim:
                n = min(n, hm); cash += n * M1 * (1 - NB.FEE - NB.SEC); hm -= n
        c1 = C1 if C1 == C1 else 0.0
        m1 = M1 if M1 == M1 else 0.0
        eq = cash + ht * float(T[N]) + hp * float(S[N]) + (hs + hc) * c1 + hm * m1
        rows.append(dict(date=N, eq=eq, ht=ht, hp=hp, hs=hs, hc=hc, hm=hm, cash=cash, wC=hc * c1 / eq, wM=hm * m1 / eq))
    df = pd.DataFrame(rows).set_index("date")
    tr = pd.DataFrame(trades, columns=["in", "out", "ret", "k"])
    return (df, tr, tickets) if keep else (df, tr)
