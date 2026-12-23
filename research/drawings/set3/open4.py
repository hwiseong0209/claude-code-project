import sys, numpy as np, pandas as pd
SP = sys.argv[1]; q = pd.read_pickle(f"{SP}/set3/sent.pkl")[4]; I = pd.read_pickle(f"{SP}/set3/idx.pkl")[q["t"]] * q["s"]; end = q["d"]; A = I[I.index > end].iloc[:150]; P = I.c.shift(1); z = [z for z in q["ls"] if z[0] == "깨진"][0][1]; line = lambda d: z[0] + z[1] * (259 + (d - end).days / 7 - z[2])
print("지수", q["t"], "끝난 주", end.date(), "종가", round(q["x"].c.iloc[-1]), "실제", round(q["x"].c.iloc[-1] / q["s"], 1))
def short(entry, stop, tp):
    v, p, worst = 1.0, None, 0
    for d, r in A.iterrows():
        lev = lambda px: v * (1 - 3 * (px / P[d] - 1)); fresh = False
        if p is None and r.h >= entry(d): px0 = max(r.o, entry(d)); p = lev(px0); d0 = d; fresh = True
        if p is not None:
            if r.h >= stop(d): px = max(r.o, stop(d)) if not fresh else stop(d); return f"{d0.date()} {px0:,.0f} → 손절 {d.date()} {px:,.0f} {(lev(px)*.999/(p*1.001)-1)*100:+.1f}%"
            if not fresh and r.l <= tp: px = min(r.o, tp); return f"{d0.date()} {px0:,.0f} → 익절 {d.date()} {px:,.0f} {(lev(px)*.999/(p*1.001)-1)*100:+.1f}% (중간 최악 {worst*100:+.1f}%)"
        v = lev(r.c)
        if p is not None: worst = min(worst, v / p - 1)
    return "진입 없음" if p is None else f"{d0.date()} → 보유 {d.date()} {r.c:,.0f} {(v*.999/(p*1.001)-1)*100:+.1f}%"
print("사용자 계획:", short(line, lambda d: 1891, 1695)); print("FVG 꼭대기 1849 진입:", short(lambda d: 1849, lambda d: 1891, 1695)); print("지금 바로 숏:", short(lambda d: 0, lambda d: 1891, 1695)); print("선 +2% 손절이었으면:", short(line, lambda d: line(d) * 1.02, 1695))
for d, r in A.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna().iterrows(): print(d.date(), f"시 {r.o:,.0f} 고 {r.h:,.0f} 저 {r.l:,.0f} 종 {r.c:,.0f} | 선 {line(d):,.0f}")
