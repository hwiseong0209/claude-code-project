import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg")
from PIL import Image
SP = sys.argv[1]
exec(open(f"{SP}/tl/gradeF.py").read().split("cm = (xs < 1800)")[0].replace('SP, tag = sys.argv[1], "F"', 'tag = "F"'))   # 축 재구성, inv(), x, n, tE, D
L = pd.read_pickle(f"{SP}/tl/up/lineF.pkl"); cf1 = L["cf"]
im2 = np.asarray(Image.open(f"{SP}/tl/up/markF2.png").convert("RGB")).astype(int); im1 = np.asarray(Image.open(f"{SP}/tl/up/markF.png").convert("RGB")).astype(int)
isred = lambda a: (a[:, :, 0] > 140) & (a[:, :, 1] < 90) & (a[:, :, 2] < 90)
new = isred(im2) & ~isred(im1)
ys, xs = np.nonzero(new); pts = {}
for px, py in zip(xs, ys): pts.setdefault(px, []).append(py)
P = np.array([(px, np.median(v)) for px, v in sorted(pts.items()) if len(v) >= 4 and px > 330]); B2 = inv(P)
sel = B2[:, 0] >= B2[-1, 0] - 80; cf2 = np.polyfit(B2[sel, 0], B2[sel, 1], 2); res = B2[sel, 1] - np.polyval(cf2, B2[sel, 0])
print(f"아래 선: 봉 {B2[0,0]:.0f} {B2[0,1]:,.0f} → 봉 {B2[-1,0]:.0f} {B2[-1,1]:,.0f} | 끝부분 오차 ±{np.abs(res).max():.0f}")
bar = lambda t: (n - 1) + (pd.Timestamp(t) - tE).days / 7
L1 = lambda t: np.polyval(cf1, bar(t)); L2 = lambda t: np.polyval(cf2, bar(t))
print(f"문제 끝 {tE.date()} 종가 {x.c.iloc[-1]:,.0f} | 위 선 {L1(tE):,.0f} | 아래 선 {L2(tE):,.0f}")
I = D["2007-10-01":"2008-12-31"]; pc = I.c.shift(1); r = I.c.pct_change().fillna(0)
TQ = pd.Series(100 * np.cumprod(1 + 3 * r - 0.01 / 252), I.index); tpc = TQ.shift(1)
fill = lambda t, lv: tpc[t] * (1 + 3 * (min(I.o[t], lv) / pc[t] - 1))
plan = [("1차 위 선", L1, 0.5), ("2차 아래 선", L2, 0.5)]
held, done, touch, bounce, trades, cash_pnl = [], set(), None, None, [], 0.0
for t in I["2008-01-01":"2008-04-30"].index:
    S = L2(t) * 0.99
    if bounce is None:
        for j, (nm, f, w) in enumerate(plan):
            if j not in done and I.l[t] <= f(t) and f(t) > S: done.add(j); held.append((t, nm, f(t), fill(t, f(t)), w))
        if held and (I.l[t] <= L1(t) or I.l[t] <= L2(t) * 1.0): touch = touch or t
    if held and I.l[t] <= S:
        for h in held: trades.append((t, "컷 아래선-1%", h, fill(t, S)))
        held = []; break
    if held and touch is not None and t > touch and I.c[t] > pc[t] and bounce is None:
        bounce = t; half = [(h[0], h[1], h[2], h[3], h[4] / 2) for h in held]
        for h in half: trades.append((t, "반등 1일차 절반", h, TQ[t]))
        held = half; continue
    if bounce is not None and held:
        for h in held: trades.append((t, "반등 2일차 나머지", h, TQ[t]))
        held = []; print("  → 포지션 종료", t.date()); break
for t, nm, lv, p, w in sorted({(h[0], h[1], h[2], h[3], h[4]) for _, _, h, _ in trades if True}, key=lambda z: z[0]): pass
seen = {}
for t, why, h, p in trades: seen.setdefault((h[0], h[1]), h)
for (t, nm), h in sorted(seen.items()): print(f"  매수 {t:%m/%d} {nm} 지수 {h[2]:,.0f} → TQQQ {h[3]:.2f}")
for t, why, h, p in trades: print(f"  매도 {t:%m/%d} {why} ({h[1]} 몫 {h[4]:.1%}) TQQQ {p:.2f} → {p/h[3]-1:+.1%} | 지수 종가 {I.c[t]:,.0f}")
tot = sum(h[4] * (p / h[3] - 1) for _, _, h, p in trades); used = sum(h[4] for _, _, h, _ in trades)
print(f"  총 자금 대비 손익 {tot:+.1%} (투입 {used:.0%})")
print("  1월 일봉:", " ".join(f"{d:%m/%d}:{c:,.0f}(저{l:,.0f})" for d, c, l in zip(I["2008-01-14":"2008-01-31"].index, I.c["2008-01-14":"2008-01-31"], I.l["2008-01-14":"2008-01-31"])))
z = I["2008-01-22":"2008-04-18"]; g = z.l / z.index.map(L2) - 1
print(f"  13주 안 아래 선과 가장 가까운 날 {g.idxmin():%m/%d} 저 {z.l[g.idxmin()]:,.0f} 아래 선 {L2(g.idxmin()):,.0f} ({g.min():+.1%})")
pd.to_pickle(dict(cf1=cf1, cf2=cf2, n=n, tE=tE), f"{SP}/tl/up/lineF2.pkl")
