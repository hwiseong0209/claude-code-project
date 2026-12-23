"""실전(실행) 백테스트 2000~ : 상장 전 TQQQ(3배)·QID(−2배)·SOXL(SOX 3배)은 합성 가격 + 가상 분할($20~200), 상장 뒤는 실제.
사용: import 후 run(G) -> df.  G = 날짜별 격자"""
import sys, warnings; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path.insert(0, f"{SP}/ptp")
import numpy as np, pandas as pd
import sim_p as sim, final_engine as E, nasdaq_bot as NB, exec_bt as X
IDX = sim.IDX
A = pd.Timestamp("1999-12-01")

def back_band(P, L, lo=20.0, hi=200.0):
    """L(첫 실제일) 전 가격 P를 뒤로 가며 $lo~hi 안에 두는 가상 분할. 반환: 보여 줄 가격, {날짜: 보유 배수}"""
    out = P.copy(); f = 1.0; fs = {}
    dates = [d for d in P.index if d < L][::-1]
    for d in dates:
        v = P[d]
        while v / f > hi: f *= 4.0
        while v / f < lo: f /= 4.0
        fs[d] = f; out[d] = v / f
    ev = {}; prev = None
    for d in dates[::-1] + [L]:
        fd = fs.get(d, 1.0)
        if prev is not None and fd != prev: ev[d] = fd / prev
        prev = fd
    return out, ev

def extend(real, rets, first):
    """real(상장 뒤 실제 가격)의 first 이전을 rets(일간 수익률)로 거꾸로 이어 붙임"""
    c = (1 + rets.fillna(0)).cumprod()
    syn = real[first] * c / c[first]
    return real.where(real.index >= first, syn)

m = E.market("NDX"); cash = E.cash_series(IDX); r1 = m["r1"]
# TQQQ
fT = sim.T.first_valid_index(); T = extend(sim.T, pd.Series(m["r3"], IDX), fT)
T, evT = back_band(T[T.index >= A], fT); T = T.reindex(IDX)
# QID (−2배)
fS = sim.S.first_valid_index(); rq = E.lev_real(None, IDX, r1, -2, cash)
S = extend(sim.S, rq, fS); S, evS = back_band(S[S.index >= A], fS); S = S.reindex(IDX)
SPL = {"TQQQ": {**evT, **sim.SPL["TQQQ"]}, "QID": {**evS, **sim.SPL["QID"]}}
# SOXL (D.pkl = SOX 3배 합성 연속, OHLC)
D = pd.read_pickle(f"{SP}/soxl/D.pkl").reindex(IDX)
SO0 = sim.SO.copy(); fX = SO0.close.first_valid_index()
k = SO0.close[fX] / D.C[fX]
sc = (D.C * k).where(IDX < fX, SO0.close)
sc2, evX = back_band(sc[sc.index >= A], fX); f_ = (sc / sc2.reindex(IDX)).where(IDX < fX, 1.0)
SO = pd.DataFrame({c: (D[c[0].upper()] * k / f_).where(IDX < fX, SO0[c]) for c in ("open", "high", "low", "close")}, index=IDX)
SPLS = {**evX, **sim.SPLS}
# SOXX RSI용: SOXX 상장(2001-07) 전은 D.X(SOX 지수 대용)로
xa = sim.XA; fx = xa.first_valid_index(); xd = D.X.dropna()
xpre = xd[xd.index < fx] * (xa[fx] / xd[fx])
XA = pd.concat([xpre[xpre.index >= "1998-01-01"], xa]).sort_index()
XUP = XA.diff().clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
XDN = (-XA.diff().clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()

def run(G, start="2000-01-03"):
    sim.T, sim.S, sim.SPL, sim.SO, sim.SPLS, sim.XA, sim.XUP, sim.XDN = T, S, SPL, SO, SPLS, XA, XUP, XDN
    sim.G = G
    df, _ = sim.run(None, start=start)
    return df

def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100

if __name__ == "__main__":
    print("TQQQ 합성 시작", T.first_valid_index().date(), "실제", fT.date(), "가상 분할", len(evT), "| QID 실제", fS.date(), len(evS), "| SOXL 실제", fX.date(), len(evX))
    print("가격 범위 2000~2010: TQQQ", round(T["2000":"2010-02"].min(), 1), round(T["2000":"2010-02"].max(), 1), "QID", round(S["2000":"2006-07"].min(), 1), round(S["2000":"2006-07"].max(), 1),
          "SOXL", round(SO.close["2000":"2010-02"].min(), 1), round(SO.close["2000":"2010-02"].max(), 1))
    # 이음매 확인: 상장 전후 수익률 = 합성/실제 그대로인지
    for nm, P, r, f, ev in (("TQQQ", T, pd.Series(m["r3"], IDX), fT, evT), ("QID", S, rq, fS, evS)):
        pr = P.pct_change(); adj = pd.Series(1.0, IDX)
        for d, x in ev.items(): adj[d] = x
        rr = (P * adj / P.shift(1) - 1)
        w = rr[(IDX > A + pd.Timedelta(days=5)) & (IDX < f)]
        print(nm, "상장 전 수익률 오차 최대", float((w - r.reindex(w.index)).abs().max()))
