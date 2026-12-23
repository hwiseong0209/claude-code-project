"""개장 전 부분 익절 + 봇 동기화(주문표 다시 만들기) 실행 백테스트. exec_bt.simulate7 복사 + 개장 전 훅"""
import sys, warnings, pickle, time
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/bot"); sys.path.insert(0, "/home/user/quant/src")
import numpy as np, pandas as pd, nasdaq_bot as NB, exec_bt as X, final_engine as E
NB.SHORT, NB.SHORT_K = "QID", 2.0
IDX = E.market("NDX")["idx"]
G = X.load_grids("/home/user/quant/grids_v13v14s")
Q, T, S, SPL = X.prices(IDX, "real")
SO, XA, XUP, XDN, SPLS = X.soxl_data(IDX, "real")
def oratio(t):
    o = NB.raw_ohlc(t).reindex(IDX)
    return (o.open / o.close.shift(1))       # 시가 / 전날 종가 (분할 수정 시리즈라 분할 무관)
ROT, ROS, ROQ = oratio("TQQQ"), oratio("QID"), oratio("QQQ")
SLIP = 0.0005
PEAK = {'v': 0.0}

def run(rule=None, rebuild=True, start=None):
    """rule: dict(sym in {'QID','TQQQ','both'}, ladder=[(X,p),...] (p=원래 보유 대비 파는 비율), basis='day'|'cost')"""
    days = [d for d in IDX if d in G and (start is None or d >= pd.Timestamp(start))]
    pos = {d: i for i, d in enumerate(IDX)}
    ht = hp = hs = 0.0; cash = 14000.0; sx = NB.new_sx()
    avg = {"TQQQ": 0.0, "QID": 0.0}
    rows, ev = [], []
    PEAK['v'] = 0.0
    for B in days:
        q0, t0, s0 = float(Q[B]), float(T[B]), float(S[B])
        c0 = float(SO.close[B]) if not pd.isna(SO.close[B]) else 0.0
        xs = (float(XA[B]), float(XUP[B]), float(XDN[B])) if B in XA.index else None
        k = pos[B] + 1
        if k >= len(IDX): break
        N = IDX[k]
        if pd.isna(T[N]) or pd.isna(S[N]): break
        tk = None
        if rule is not None:
            orig = NB.make_ticket(G[B], ht, hp, cash, hs, sx, q0, t0, s0, c0, xs, cfg=NB.SOXL_CFG)
            sold_any = False
            for sym, h_, px0, ro in (("QID", hp, s0, ROS), ("TQQQ", ht, t0, ROT)):
                if rule["sym"] not in (sym, "both") or h_ <= 0 or N in SPL[sym] or pd.isna(ro[N]): continue
                po = px0 * float(ro[N])                     # 개장 직전 가격(시가로 대신)
                base = px0 if rule.get("basis", "day") == "day" else (avg[sym] or px0)
                g = po / base - 1
                if rule.get("trig") == "qqq" and sym == "QID": g = -2 * (float(ROQ[N]) - 1)
                if rule.get("px") == "close": po = float((T if sym == "TQQQ" else S)[N])
                mode = rule.get("mode", "ladder")
                if mode == "protect":
                    if sym != "QID" or not avg["QID"]: continue
                    gnow = s0 / avg["QID"] - 1; pk = PEAK["v"]
                    if not (pk >= rule["A"] and gnow <= pk * rule["k"]): continue
                    n = int(h_)
                    po = (s0 * (1 - 2 * float(KR[N])) if N in KR.index else None) if rule.get("px") == "kst" else (s0 * (1 - 2 * (float(ROQ[N]) - 1)) if rule.get("px", "open") == "open" else float(S[N]))
                    if po is None: continue
                elif mode == "ladder":
                    frac = sum(p for x_, p in rule["ladder"] if g >= x_)
                    n = int(np.floor(h_ * min(frac, 1.0)))
                elif mode == "placebo":
                    n = int(np.floor(h_ * rule["p"])) if rule["rng"].random() < rule["prob"] else 0
                else:                                   # grid: 종가가 지금(개장 전) 값이면 v15가 원할 보유까지만 미리 줄임
                    if g < rule.get("X", 0.0) or pd.isna(ROQ[N]): continue
                    gg = G[B]; xg = gg["x"]; xp = float(ROQ[N]) - 1
                    Tl, Sl = t0 * (1 + 3 * xg), s0 * (1 - NB.SHORT_K * xg)
                    eqP = cash + ht * Tl + hp * Sl
                    tgt = (gg["pw"] * eqP / Sl) if sym == "QID" else (gg["tw"] * eqP / Tl)
                    tg = float(np.interp(xp, xg, tgt))
                    n = int(np.floor(max(h_ - tg, 0.0) * rule.get("p", 1.0)))
                if n <= 0: continue
                cash += n * po * (1 - NB.FEE - NB.SEC - SLIP)
                if sym == "QID": hp -= n
                else: ht -= n
                sold_any = True
                ev.append((N, sym, g, n * po, float((T if sym == "TQQQ" else S)[N]) / po - 1))
            if sold_any and rebuild:
                orders, so, bud = NB.make_ticket(G[B], ht, hp, cash, hs, sx, q0, t0, s0, c0, xs, cfg=NB.SOXL_CFG)
            else:
                orders, so, bud = orig
            tk = dict(orders=orders, soxl=so, budget=bud)
        else:
            orders, so, bud = NB.make_ticket(G[B], ht, hp, cash, hs, sx, q0, t0, s0, c0, xs, cfg=NB.SOXL_CFG)
            tk = dict(orders=orders, soxl=so, budget=bud)
        skip = set()
        for sym in ("TQQQ", NB.SHORT):
            if N in SPL[sym]:
                r = SPL[sym][N]
                if sym == "TQQQ": ht = float(round(ht * r)); avg["TQQQ"] /= r
                else: hp = float(round(hp * r)); avg["QID"] /= r
                skip.add(sym)
        if N in SPLS:
            r = SPLS[N]; hs = float(round(hs * r)); sx = dict(sx, avg=sx["avg"] / r); skip.add("SOXL")
        O1, H1, C1 = (float(SO.open[N]), float(SO.high[N]), float(SO.close[N])) if not pd.isna(SO.close[N]) else (np.nan,) * 3
        ht0, hp0 = ht, hp
        ht, hp, cash, hs, sx, fills = NB.apply_ticket(tk, ht, hp, cash, hs, sx, float(T[N]), float(S[N]), O1, H1, C1, N, skip=skip)
        for f in fills:                      # 평단 갱신
            if "매수" in f[1] and f[0] in ("TQQQ", "QID"):
                h_before = ht0 if f[0] == "TQQQ" else hp0
                avg[f[0]] = (avg[f[0]] * h_before + f[2] * f[3]) / (h_before + f[2]); 
                if f[0] == "TQQQ": ht0 += f[2]
                else: hp0 += f[2]
        if ht <= 0: avg["TQQQ"] = 0.0
        if hp <= 0: avg["QID"] = 0.0
        PEAK['v'] = max(PEAK['v'], float(S[N]) / avg["QID"] - 1) if (hp > 0 and avg["QID"]) else 0.0
        eq = cash + ht * float(T[N]) + hp * float(S[N]) + (hs * C1 if hs > 0 else 0.0)
        rows.append(dict(date=N, eq=eq, ht=ht, hp=hp, hs=hs, cash=cash))
    return pd.DataFrame(rows).set_index("date"), pd.DataFrame(ev, columns=["date", "sym", "g", "usd", "rest"])

if __name__ == "__main__":
    t = time.time()
    df, _ = run(None)
    ref = pd.read_pickle("/home/user/quant/research_v10/exec_v13v14s.pkl")
    j = df.index.intersection(ref.index)
    print("days", len(df), "maxdiff eq rel", float((df["eq"][j] / ref["eq"][j] - 1).abs().max()), "sec", round(time.time() - t))
