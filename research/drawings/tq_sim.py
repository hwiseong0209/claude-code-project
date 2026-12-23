"""사용자 규칙: 지수가 구간에 오면 TQQQ 분할 매집 / 지수가 선 -1% 닿으면 그 자리에서 TQQQ 전량 컷 / 반등하면 익절.
TQQQ 체결가 근사: 지수가 L에 닿은 순간 = TQQQ 전일 종가 x (1 + 3 x (L/지수 전일 종가 - 1)), 갭이면 TQQQ 시가."""
import sys, numpy as np, pandas as pd
sys.path[:0] = ["/home/user/quant/bot"]; import nasdaq_bot as NB
SP = sys.argv[1]
def daily(tk, a, b):
    j = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tk}?period1={int(pd.Timestamp(a).timestamp())}&period2={int(pd.Timestamp(b).timestamp())}&interval=1d")["chart"]["result"][0]; q = j["indicators"]["quote"][0]
    return pd.DataFrame(dict(o=q["open"], h=q["high"], l=q["low"], c=q["close"]), index=pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna()
def run(name, I, T, line, levels, a, b):
    TP = I.h[pd.Timestamp(a) - pd.Timedelta(weeks=26):pd.Timestamp(a) - pd.Timedelta(days=1)].max(); tpd = I.h[pd.Timestamp(a) - pd.Timedelta(weeks=26):pd.Timestamp(a) - pd.Timedelta(days=1)].idxmax(); sold = None
    I = I[I.index >= pd.Timestamp(a) - pd.Timedelta(days=7)]; T = T.reindex(I.index)
    buys, done, stop = [], set(), None
    for i in range(1, len(I)):
        t = I.index[i]
        if t < pd.Timestamp(a) or t > pd.Timestamp(b): continue
        r, pc, tp = I.iloc[i], I.c.iloc[i - 1], T.c.iloc[i - 1]
        fill = lambda L: T.o.iloc[i] if r.o <= L else tp * (1 + 3 * (L / pc - 1))
        S = line(t) * 0.99
        for j, L in enumerate(levels(t)):
            if j not in done and L > S and r.l <= L: done.add(j); buys.append((t, L, fill(L)))
        if buys and r.l <= S: stop = (t, S, fill(S)); break
        if buys and r.h >= TP: sold = (t, TP, T.o.iloc[i] if r.o >= TP else tp * (1 + 3 * (TP / pc - 1))); break
    print(f"\n[{name}] 전 고점(익절) {tpd:%Y-%m-%d} {TP:,.0f}")
    if not buys: print("  구간에 안 옴 → 매매 없음"); return
    avg = np.mean([p for *_, p in buys])
    for t, L, p in buys: print(f"  매수 {t:%m/%d} 지수 {L:,.0f} → TQQQ {p:.2f}")
    end = (stop or sold)[0] if (stop or sold) else pd.Timestamp(b); path = T.c[buys[0][0]:end]
    print(f"  TQQQ 평단 {avg:.2f} ({len(buys)}/{len(levels(buys[0][0]))} 체결) | 반등 최고 종가 {path.idxmax():%m/%d} {path.max():.2f} ({path.max()/avg-1:+.1%})")
    if sold: print(f"  익절 {sold[0]:%m/%d} 지수 {sold[1]:,.0f}(전 고점) → TQQQ {sold[2]:.2f} ({sold[2]/avg-1:+.1%}) · 남은 매수 취소")
    elif stop: print(f"  컷 {stop[0]:%m/%d} 지수 {stop[1]:,.0f}(선 -1%) → TQQQ {stop[2]:.2f} ({stop[2]/avg-1:+.1%})")
    else: print(f"  기간 안 컷 없음 | 기간 끝 {T.c[:b].index[-1]:%m/%d} TQQQ {T.c[:b].iloc[-1]:.2f} ({T.c[:b].iloc[-1]/avg-1:+.1%})")
    return avg
# 퀴즈 B
IB, TB = daily("%5EIXIC", "2011-07-01", "2011-12-31"), daily("TQQQ", "2011-07-01", "2011-12-31")
cf = np.load(f"{SP}/tl/up/curveB.npy"); lineB = lambda t: np.polyval(cf, 81 + (t - pd.Timestamp("2011-07-22")).days / 7)
avgB = run("퀴즈 B · 동그라미 2,647~2,778 세 번", IB, TB, lineB, lambda t: [2778, 2712, 2647], "2011-07-29", "2011-09-21")
w = TB.c["2011-08-03":"2011-10-21"]; print(f"  컷 안 했으면: TQQQ 최저 종가 {w.idxmin():%m/%d} {w.min():.2f} ({w.min()/avgB-1:+.1%}), 13주 뒤 10/21 {w.iloc[-1]:.2f} ({w.iloc[-1]/avgB-1:+.1%})")
# 퀴즈 C
IC, TC = daily("%5EIXIC", "2018-01-01", "2019-06-30"), daily("TQQQ", "2018-01-01", "2019-06-30")
m, c0 = np.load(f"{SP}/tl/up/lineC.npy"); lineC = lambda t: m * (264 + (t - pd.Timestamp("2018-01-23")).days / 7) + c0
lv = lambda t: [lineC(t) * 1.03, lineC(t) * 1.015, lineC(t) * 1.0]
run("퀴즈 C · 13주 (선 +3% / +1.5% / 선)", IC, TC, lineC, lv, "2018-01-30", "2018-04-27")
run("퀴즈 C · 그 뒤 2018년 10월", IC, TC, lineC, lv, "2018-09-01", "2018-12-31")
w = TC.c["2018-10-01":"2018-12-31"]; print(f"  컷 안 했으면: TQQQ 12월 최저 종가 {w.idxmin():%m/%d} {w.min():.2f}")
