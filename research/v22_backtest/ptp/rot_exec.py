"""3배 회전 실행 백테스트: v15 격자(그대로) + 상승장 3배 상품을 TQQQ/SOXL/UPRO 중 모멘텀 1등으로.
갈아탈 때: 그날 종가에 기존 상품 전량 LOC 매도(넉넉한 지정가) → 다음 날 새 상품 계단 주문(같은 종가 매도 대금으로는 못 삼)."""
import sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import sim
X, NB, E = sim.X, sim.NB, sim.E
IDX, G = sim.IDX, sim.G
Q, S, SPL = sim.Q, sim.S, sim.SPL
def real_close(t):
    c = NB.raw_close(t).reindex(IDX).close
    fac, sp = X.split_factors(t, IDX)
    return c * fac, sp
LP, LSPL = {}, {}
LP["Q"], LSPL["Q"] = sim.T, SPL["TQQQ"]
LP["S"], LSPL["S"] = real_close("SOXL")
LP["P"], LSPL["P"] = real_close("UPRO")
ADJ = {"Q": NB.adj_close("QQQ").reindex(IDX).ffill(), "S": NB.adj_close("SOXX").reindex(IDX).ffill(), "P": NB.adj_close("SPY").reindex(IDX).ffill()}
_, INFO = E.run(E.market("NDX"), **NB.PARAMS)
BEAR = INFO["ind"]["bear"].reindex(IDX).fillna(False).astype(bool)
def picks(cands="SP", ns=(42, 63, 84, 126), gap=0.02):
    sc = {k: sum(ADJ[k] / ADJ[k].shift(n) - 1 for n in ns) / len(ns) for k in "QSP"}
    best_k = pd.Series("Q", index=IDX); best = sc["Q"]
    for k in cands:
        sw = (sc[k] - best > gap); best_k = best_k.where(~sw, k); best = np.maximum(best, sc[k])
    best_k = best_k.where(~BEAR, "Q")
    for k in "SP":   # 데이터 없는 날은 TQQQ
        best_k = best_k.where(~((best_k == k) & LP[k].isna()), "Q")
    return best_k
def run(pick, end=None):
    days = [d for d in IDX if d in G and (end is None or d <= pd.Timestamp(end))]
    pos = {d: i for i, d in enumerate(IDX)}
    cur, hl, hp, hs, cash, sx = "Q", 0.0, 0.0, 0.0, 14000.0, NB.new_sx()
    rows, nsw = [], 0
    for B in days:
        k = pos[B] + 1
        if k >= len(IDX): break
        N = IDX[k]
        want = pick[B]
        if pd.isna(LP[want][N]) or pd.isna(LP[want][B]): want = cur if not pd.isna(LP[cur][N]) else "Q"
        if pd.isna(LP[cur][N]) or pd.isna(S[N]): break
        if want != cur and hl <= 0: cur = want
        switching = want != cur
        q0, l0, s0 = float(Q[B]), float(LP[cur][B]), float(S[B])
        c0 = float(sim.SO.close[B]) if not pd.isna(sim.SO.close[B]) else 0.0
        xs = (float(sim.XA[B]), float(sim.XUP[B]), float(sim.XDN[B])) if B in sim.XA.index else None
        orders, so, bud = NB.make_ticket(G[B], hl, hp, cash, hs, sx, q0, l0, s0, c0, xs, cfg=NB.SOXL_CFG)
        if switching:
            orders = [o for o in orders if o[0] != "TQQQ"] + [("TQQQ", "LOC 매도", int(hl), np.ceil(l0 * 0.7 * 100) / 100, None)]
            nsw += 1
        tk = dict(orders=orders, soxl=so, budget=bud)
        skip = set()
        if N in LSPL[cur]:
            r = LSPL[cur][N]; hl = float(round(hl * r)); skip.add("TQQQ")
        if N in SPL[NB.SHORT]:
            r = SPL[NB.SHORT][N]; hp = float(round(hp * r)); skip.add(NB.SHORT)
        if N in sim.SPLS:
            r = sim.SPLS[N]; hs = float(round(hs * r)); sx = dict(sx, avg=sx["avg"] / r); skip.add("SOXL")
        O1, H1, C1 = (float(sim.SO.open[N]), float(sim.SO.high[N]), float(sim.SO.close[N])) if not pd.isna(sim.SO.close[N]) else (np.nan,) * 3
        hl, hp, cash, hs, sx, fills = NB.apply_ticket(tk, hl, hp, cash, hs, sx, float(LP[cur][N]), float(S[N]), O1, H1, C1, N, skip=skip)
        if switching and hl <= 0: cur = want
        eq = cash + hl * float(LP[cur][N]) + hp * float(S[N]) + (hs * C1 if hs > 0 and not np.isnan(C1) else 0.0)
        rows.append(dict(date=N, eq=eq, cur=cur, hl=hl, hp=hp, cash=cash))
    return pd.DataFrame(rows).set_index("date"), nsw
def st(e, a, b=None):
    e = e[e.index >= pd.Timestamp(a)]; e = e[e.index <= pd.Timestamp(b)] if b else e
    y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
if __name__ == "__main__":
    END = "2026-11-21"
    base, _ = run(pd.Series("Q", index=IDX), END)
    ref = pd.read_pickle("/home/user/quant/research_v10/exec_v13v14s.pkl")["eq"]
    j = base.index.intersection(ref.index); print("기준 재현 최대 차이", float((base["eq"][j] / ref[j] - 1).abs().max()))
    res = {"v15": base}
    V = [("회전 SOXL·UPRO 4기간 2%p", dict(cands="SP", gap=0.02)), ("회전 SOXL·UPRO 4기간 0%p", dict(cands="SP", gap=0.0)),
         ("회전 SOXL·UPRO 4기간 5%p", dict(cands="SP", gap=0.05)), ("회전 SOXL만 4기간 2%p", dict(cands="S", gap=0.02)),
         ("회전 UPRO만 4기간 2%p", dict(cands="P", gap=0.02)), ("회전 SOXL·UPRO 63일 0%p", dict(cands="SP", ns=(63,), gap=0.0)),
         ("회전 SOXL·UPRO 84일 5%p", dict(cands="SP", ns=(84,), gap=0.05))]
    for nm, kw in V:
        df, nsw = run(picks(**kw), END); res[nm] = df
        a, b, c = st(df["eq"], "2010-02-12", "2017-12-31"), st(df["eq"], "2018-01-01"), st(df["eq"], "2010-02-12")
        print(f"{nm:24s} 2010~17 {a[0]:5.1f}%/{a[1]:4.0f}% 2018~ {b[0]:5.1f}%/{b[1]:4.0f}% 전체 {c[0]:5.1f}%/{c[1]:4.0f}% 갈아타기 {nsw}회 (연 {nsw/16.8:.1f})", flush=True)
    a, b, c = st(base["eq"], "2010-02-12", "2017-12-31"), st(base["eq"], "2018-01-01"), st(base["eq"], "2010-02-12")
    print(f"{'v15':24s} 2010~17 {a[0]:5.1f}%/{a[1]:4.0f}% 2018~ {b[0]:5.1f}%/{b[1]:4.0f}% 전체 {c[0]:5.1f}%/{c[1]:4.0f}%")
    pd.to_pickle(res, "rot_exec.pkl")
    yr = pd.DataFrame({k: v["eq"] for k, v in res.items() if k in ("v15", "회전 SOXL·UPRO 4기간 2%p")}).resample("YE").last().pct_change().dropna() * 100
    yr.index = yr.index.year; print(yr.round(0).T.to_string())
