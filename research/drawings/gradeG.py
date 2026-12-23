import sys, numpy as np, pandas as pd
SP = sys.argv[1]
exec(open(f"{SP}/tl/gradeF.py").read().split("cm = (xs < 1800)")[0].replace('SP, tag = sys.argv[1], "F"', 'tag = "G"').replace('print("축 검증', '0 and print("축 검증'))
print("축 검증: y=389 →", round(inv(np.array([[1000, 389]]))[0, 1]), "(4,000), y=732 →", round(inv(np.array([[1000, 732]]))[0, 1]), "(3,000)")
cm = xs < 1870; pts = {}
for px, py in zip(xs[cm], ys[cm]): pts.setdefault(px, []).append(py)
P = np.array([(px, np.median(v)) for px, v in sorted(pts.items()) if len(v) >= 4]); B = inv(P)
sel = B[:, 0] >= B[-1, 0] - 60; cf = np.polyfit(B[sel, 0], B[sel, 1], 2); res = B[sel, 1] - np.polyval(cf, B[sel, 0])
print(f"선: 봉 {B[0,0]:.0f} {B[0,1]:,.0f} → 봉 {B[-1,0]:.0f} {B[-1,1]:,.0f} | 끝부분 오차 ±{np.abs(res).max():.0f}")
cz = (xs >= 1938) & (xs <= 1962) & (ys >= 240) & (ys <= 360)
zt, zb = inv(np.array([[1950, ys[cz].min()]]))[0, 1], inv(np.array([[1950, ys[cz].max()]]))[0, 1]
print(f"동그라미 가격 범위 {zb:,.0f} ~ {zt:,.0f}")
bar = lambda t: (n - 1) + (pd.Timestamp(t) - tE).days / 7; line = lambda t: np.polyval(cf, bar(t))
print(f"문제 구간 {x.index[0].date()} ~ {tE.date()} | 마지막 종가 {x.c.iloc[-1]:,.0f} | 그때 선 {line(tE):,.0f} | 선 시작 봉 날짜 {x.index[int(round(B[0,0]))].date()} 저 {x.l.iloc[int(round(B[0,0]))-2:int(round(B[0,0]))+3].min():,.0f}")
I = D[tE + pd.Timedelta(days=1): tE + pd.Timedelta(weeks=13)]
g = I.l / I.index.map(line) - 1
print(f"13주: 지수 최저 {I.l.min():,.0f} ({I.l.idxmin():%m/%d}) | 동그라미 위 끝까지 {I.l.min()/zt-1:+.1%} | 선까지 최근접 {g.min():+.1%} ({g.idxmin():%m/%d}) | 13주 뒤 종가 {I.c.iloc[-1]:,.0f} ({I.c.iloc[-1]/x.c.iloc[-1]-1:+.1%}) | 최고 {I.h.max():,.0f}")
J = D[tE + pd.Timedelta(days=1): tE + pd.Timedelta(weeks=60)]; inz = J[J.l <= zt]
print("동그라미에 처음 들어온 날(1년 안):", inz.index[0].date() if len(inz) else "없음", "| 선 -1% 처음:", (J[J.l <= J.index.map(line) * 0.99].index[0].date() if (J.l <= J.index.map(line) * 0.99).any() else "없음"))
pd.to_pickle(dict(cf=cf, n=n, tE=tE, zone=(zb, zt)), f"{SP}/tl/up/lineG.pkl")
