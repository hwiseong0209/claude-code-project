import sys, numpy as np, pandas as pd
SP = sys.argv[1]; q = pd.read_pickle(f"{SP}/set3/sent.pkl")[5]; I = pd.read_pickle(f"{SP}/set3/idx.pkl")[q["t"]] * q["s"]; end = q["d"]; A = I[I.index > end].iloc[:200]; P = I.c.shift(1); W = A.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna(); z = [z for z in q["ls"] if z[0] == "하락"][0][1]; dn = [z for z in q["ls"] if z[0] == "지지"][0][1]
ln = lambda r, d: r[0] + r[1] * (259 + (d - end).days / 7 - r[2]); print("지수", q["t"], "끝난 주", end.date(), "실제", round(q["x"].c.iloc[-1] / q["s"], 1))
for d, r in W.iloc[:34].iterrows(): print(d.date(), f"시 {r.o:,.0f} 고 {r.h:,.0f} 저 {r.l:,.0f} 종 {r.c:,.0f} | 하락선 {ln(z,d):,.0f} 지지선 {ln(dn,d):,.0f}")
bot = q["x"].h.iloc[258]; top = W.l.iloc[0]; print("FVG", round(bot), "~", round(top), "생김" if top > bot else "안 생김")
def go(levels, stop, tp, B):
    v, pos, log = 1.0, [], []
    for d, r in B.iterrows():
        lev = lambda px: v * (1 + 3 * (px / P[d] - 1)); new = False
        for i, L in enumerate(levels):
            if len(pos) == i and (L is None or r.l <= L): px = r.o if L is None else min(r.o, L); pos.append(lev(px)); log.append(f"{d.date()} {px:,.0f} 매수"); new = True
        if pos:
            out = ("손절", stop if new else min(r.o, stop)) if r.l <= stop else ("익절", max(r.o, tp)) if tp and r.h >= tp and not new else None
            if out: k = lev(out[1]); return log, f"{out[0]} {d.date()} {out[1]:,.0f}", f"{np.mean([k*.999/(p*1.001)-1 for p in pos])*100:+.1f}% (넣은 비중 {len(pos)}/{len(levels)})"
        v = lev(r.c)
    return log, f"보유 {d.date()} {r.c:,.0f}", f"{np.mean([v*.999/(p*1.001)-1 for p in pos])*100:+.1f}%" if pos else "매수 없음"
B = A[A.index > W.index[0]]
if top > bot:
    for tp in (1705, 1792): print("FVG 매집, 익절", tp, go([top, (top + bot) / 2, bot], bot * .98, tp, B))
    print("전주 저점 1613 손절, 1792", go([top, (top + bot) / 2, bot], 1613, 1792, B)); print("보유", go([top, (top + bot) / 2, bot], bot * .98, None, B))
print("바로 롱(하락선 -2%=1646 손절) 1792", go([None], 1646, 1792, A)); print("바로 롱 1609 손절 1792", go([None], 1609, 1792, A)); print("바로 롱 1705 익절", go([None], 1609, 1705, A))
