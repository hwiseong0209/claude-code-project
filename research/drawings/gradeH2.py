import sys, json, io, contextlib, urllib.request, numpy as np, pandas as pd
SP, IMG = sys.argv[1:3]; FEE = 0.001; KEY = json.load(open(f"{SP}/tl/quiz_H_key.json"))
src = open(f"{SP}/tl/gradeH.py").read(); head = src[:src.index("im = np.asarray")]
sys.argv = ["x", SP, IMG]; exec(head)
im = np.asarray(Image.open(IMG).convert("RGB")).astype(int); hh, ww = im.shape[:2]; s = 2400 / ww
m = (abs(im[..., 0] - 200) < 25) & (abs(im[..., 1] - 55) < 25) & (abs(im[..., 2] - 55) < 25); pts = []
for cx in range(430, ww):
    ys = np.where(m[:, cx])[0]
    if len(ys) >= 8: pts.append(ax.transData.inverted().transform((cx * s, 1350 - np.median(ys) * s)))
pts = np.array(pts); plt.close(fig); f = pts[(pts[:, 0] > 55) & (pts[:, 0] < 274)]
sl, c = np.polyfit(f[:, 0], f[:, 1], 1); print(f"사용자 선: 기울기 {sl:.1f}/주, 흔들림 {np.std(f[:,1]-(sl*f[:,0]+c)):.0f}; 손그림 봉259 값 {np.interp(259, pts[:,0], pts[:,1]):,.0f} 직선 {sl*259+c:,.0f} 봉272 {np.interp(272, pts[:,0], pts[:,1]):,.0f}")
lo = x.l.values; a = int(np.argmin(lo[:60])); print("시작 저점", x.index[a].date(), round(lo[a]), "선", round(sl * a + c))
for dd in ("2020-03-20", "2022-05-20", "2022-06-17", "2022-09-30", "2022-10-14", "2022-12-16"):
    b = x.index.get_loc(pd.Timestamp(dd)); print(dd, "봉", b, "저", round(lo[b]), "고", round(x.h.iloc[b]), "종", round(x.c.iloc[b]), "직선", round(sl * b + c), "손그림", round(np.interp(b, pts[:, 0], pts[:, 1])))
j2 = [i for i in range(230, 260) if x.h.iloc[i] >= (sl * i + c) * .97]; print("선 -3% 안 온 주", [(x.index[i].date().isoformat(), f"{(x.c.iloc[i]/(sl*i+c)-1)*100:+.1f}%") for i in j2])
def yh(t):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={int(pd.Timestamp('2022-12-01').timestamp())}&period2={int(pd.Timestamp('2023-06-10').timestamp())}&interval=1d"
    j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))["chart"]["result"][0]; q = j["indicators"]["quote"][0]
    return pd.DataFrame(dict(o=q["open"], h=q["high"], l=q["low"], c=q["close"]), index=pd.to_datetime(j["timestamp"], unit="s").normalize())
sq, tq, ix = yh("SQQQ"), yh("TQQQ"), D["2022-12-01":"2023-06-10"]; e0 = pd.Timestamp("2023-02-06"); net = lambda p, r: r * (1 - FEE) / (p * (1 + FEE)) - 1
z = ix["2023-02-06":"2023-05-05"]; p = sq.o[e0]; ln = lambda t: sl * (t - x.index[0]).days / 7 + c
print("2/6 시가 지수", round(ix.o[e0]), "SQQQ", round(p, 2)); t = pd.DataFrame(dict(o=z.o, h=z.h, l=z.l, c=z.c, line=[ln(i) for i in z.index], sq=sq.c.reindex(z.index).map(lambda v: net(p, v) * 100))); print(t.iloc[:32].round(1).to_string())
print("13주 최저", z.l.idxmin().date(), round(z.l.min()), f"{(z.l.min()/KEY['last_close']-1)*100:+.1f}%", "최고", z.h.idxmax().date(), round(z.h.max()), "끝", round(z.c.iloc[-1]), f"{(z.c.iloc[-1]/KEY['last_close']-1)*100:+.1f}%", "SQQQ 끝", f"{t.sq.iloc[-1]:+.1f}%", "최고/최저", t.sq.idxmax().date(), f"{t.sq.max():+.1f}", t.sq.idxmin().date(), f"{t.sq.min():+.1f}")
pd.to_pickle(dict(end=KEY["end"], slope=sl, c0=c), f"{SP}/tl/lineH2.pkl")
# 깨진 지지선에 밑에서 닿은 자리: -5% 먼저 vs +5% 먼저 (13주 안)
F = pd.read_pickle(f"{SP}/tp/flip2.pkl"); d0 = sorted(set(F[(F.type == "깨진지지선") & (F.d0 >= "2000")].d0)); A = D["2000":]
def first(i):
    b = A.c.iloc[i]; w = A.iloc[i + 1:i + 66]; dn = np.where(w.l <= b * .95)[0]; up = np.where(w.h >= b * 1.05)[0]; dn = dn[0] if len(dn) else 999; up = up[0] if len(up) else 999
    return "하락" if dn < up else "상승" if up < dn else "없음"
r1 = pd.Series([first(A.index.get_loc(t)) for t in d0 if A.index.get_loc(t) + 66 < len(A)]); r2 = pd.Series([first(i) for i in range(0, len(A) - 66)])
b = (A.c < D.c.rolling(250).mean().reindex(A.index)).values[:len(r2)]
for nm, r in (("깨진 지지선에 닿은 자리", r1), ("아무 날", r2), ("아무 날(250일선 아래)", r2[b])): print(nm, len(r), r.value_counts(normalize=True).round(2).to_dict())
