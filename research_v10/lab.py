"""연구 공통: 시장 데이터, 실행, 성과"""
import sys, json, os, pickle, numpy as np, pandas as pd
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/macro"
sys.path.insert(0, D)
import reng as E
PARAMS = dict(instr="tqqq_cash", exec_mode="loc_cash", dist_lag=1, rsi_exit="close")

def _long(t):
    return json.load(open(f"{D}/long_{t}.json"))

def syn_market(tk, start):
    E.LOADER = _long
    try:
        base = E.yq(tk)
        base = base[base.index >= start]
        idx = base.index
        cash = E.cash_series(idx)
        r1 = base.close.pct_change().fillna(0)
        r2 = E.lev_real(None, idx, r1, 2, cash).fillna(0)
        r3 = E.lev_real(None, idx, r1, 3, cash).fillna(0)
        ri = E.lev_real(None, idx, r1, -1, cash).fillna(0)
        prevc = base.close.shift(1)
        hi3 = ((1 + 3 * (base.high / prevc - 1)) / (1 + 3 * (base.close / prevc - 1))).fillna(1.0).clip(lower=1.0)
        lo3 = ((1 + 3 * (base.low / prevc - 1)) / (1 + 3 * (base.close / prevc - 1))).fillna(1.0).clip(upper=1.0)
        m = dict(name=tk, idx=idx, P=base.close, H=base.high, L=base.low, r1=r1, r2=r2, r3=r3, ri=ri, hi3=hi3, lo3=lo3,
                 dist_c=base.close, dist_v=base.volume, cash=cash)
    finally:
        E.LOADER = None
    k = int((m["idx"] <= "2026-11-27").sum())
    m = {kk: (v.iloc[:k] if isinstance(v, pd.Series) else v) for kk, v in m.items()}
    m["idx"] = m["idx"][:k]
    return m

def markets():
    f = f"{D}/markets.pkl"
    if os.path.exists(f):
        return pickle.load(open(f, "rb"))
    E.LOADER = None
    ndx = E.market("NDX")
    k = int((ndx["idx"] <= "2026-11-27").sum())
    ndx = {kk: (v.iloc[:k] if isinstance(v, pd.Series) else v) for kk, v in ndx.items()}; ndx["idx"] = ndx["idx"][:k]
    M = dict(NDX=ndx, IXIC=syn_market("%5EIXIC", "1984-10-11"), SPX=syn_market("%5EGSPC", "1962-01-02"))
    pickle.dump(M, open(f, "wb"))
    return M

def per(eq, a, b=None):
    e = eq[(eq.index >= a) & ((eq.index <= b) if b else True)]
    e = e / e.iloc[0]
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    return (e.iloc[-1] ** (1 / yrs) - 1) * 100, (e / e.cummax() - 1).min() * 100

PERIODS = [("NDX", "2010-02-11", None, "QQQ10"), ("NDX", "2001-01-01", None, "QQQ01"),
           ("IXIC", "1986-01-01", "1993-12-31", "IX86-93"), ("IXIC", "1986-01-01", None, "IX86-26"),
           ("SPX", "1966-01-01", "1982-12-31", "SP66-82"), ("SPX", "1963-01-01", None, "SP63-26")]

def evaluate(mk_kw, M=None, names=("NDX", "IXIC", "SPX")):
    """mk_kw(market_name, m) -> run kwargs. 반환: dict 지표"""
    M = M or markets()
    eqs = {}
    for nm in names:
        kw = dict(PARAMS); kw.update(mk_kw(nm, M[nm]) or {})
        eqs[nm] = E.run(M[nm], **kw)[0]
    out = {}
    for nm, a, b, lab in PERIODS:
        if nm in eqs:
            c, d = per(eqs[nm], a, b)
            out[lab] = (round(c, 1), round(d, 1))
    return out, eqs
