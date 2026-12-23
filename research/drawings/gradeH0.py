import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.font_manager as fm; from PIL import Image
SP, IMG = sys.argv[1:3]; FEE = 0.001
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"
D = pd.read_pickle(f"{SP}/tp/ixic_daily.pkl"); W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna()
a0 = [i for i in range(W.index.searchsorted("2001-01-01"), W.index.searchsorted("2001-05-01"))]
k0 = min(a0, key=lambda i: abs(W.h.iloc[i] - 2442) + abs(W.l.iloc[i] - 2156) + abs(W.c.iloc[i] - 2262)); x = W.iloc[k0:k0 + 260]; n = 260
print("구간", x.index[0].date(), x.index[-1].date(), "첫 봉", x.iloc[0].round(0).tolist(), "끝 봉", x.iloc[-1].round(0).tolist())
fig, ax = plt.subplots(figsize=(12, 6.75), dpi=200)
for i in range(n):
    ax.vlines(i, x.l.iloc[i], x.h.iloc[i], lw=0.8)
    ax.add_patch(plt.Rectangle((i - 0.36, min(x.o.iloc[i], x.c.iloc[i])), 0.72, max(abs(x.c.iloc[i] - x.o.iloc[i]), x.c.iloc[i] * 0.0004)))
ax.set_xlim(-2, n + 16); ax.set_title("작도 연습 H · 나스닥종합 주봉 260개 (날짜 가림, 오른쪽 빈칸 = 다음 13주)", loc="left", fontsize=13, fontweight="bold")
ax.set_xticks([]); ax.tick_params(labelsize=10); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")); fig.tight_layout(); fig.canvas.draw()
im = np.asarray(Image.open(IMG).convert("RGB")).astype(int); Hh, Ww = im.shape[:2]; s = 2400 / Ww
m = (abs(im[..., 0] - 200) < 25) & (abs(im[..., 1] - 55) < 25) & (abs(im[..., 2] - 55) < 25)
pts = []
for cx in range(135, Ww):
    ys = np.where(m[:, cx])[0]
    if len(ys) >= 8: pts.append(ax.transData.inverted().transform((cx * s, 1350 - np.median(ys) * s)))
pts = np.array(pts); print("선 점", len(pts), "봉", pts[[0, -1], 0].round(1), "가격", pts[[0, -1], 1].round(0)); plt.close(fig)
sl, c = np.polyfit(pts[:, 0], pts[:, 1], 1); print(f"직선 맞춤: 봉0 {c:,.0f}, 기울기 {sl:.2f}/주, 흔들림 {np.std(pts[:,1]-(sl*pts[:,0]+c)):.0f}")
hi = x.h.values; ps = np.array([i for i in range(4, 110) if hi[i] == hi[max(0, i - 4):i + 5].max()]); q = (hi[ps] - hi[0]) / ps; j = int(np.argmax(q)); am = q[j]
print(f"규칙 선: 봉0 고점 {hi[0]:,.0f} → 봉{ps[j]} {x.index[ps[j]].date()} 고점 {hi[ps[j]]:,.0f}, 기울기 {am:.2f}/주")
for b in (46, 80, 118): print("봉", b, "사용자", round(sl * b + c), "규칙", round(am * b + hi[0]))
d = D["2002-01-01":"2006-12-31"]; bar = np.array([(t - x.index[0]).days / 7 for t in d.index]); ret = D.c.pct_change().reindex(d.index)
TQ = (1 + 3 * ret - .01 / 252).cumprod() * 100; SQ = (1 - 3 * ret - .01 / 252).cumprod() * 100
O, H, L, C = (d[z].values for z in "ohlc"); pc = np.r_[np.nan, C[:-1]]; TV, SV = TQ.values, SQ.values; net = lambda p, q: q * (1 - FEE) / (p * (1 + FEE)) - 1
i1 = d.index.searchsorted(x.index[ps[j]] + pd.Timedelta(weeks=4))
for nm, (mm, cc) in dict(사용자선=(sl, c), 규칙선=(am, hi[0])).items():
    lv = mm * bar + cc
    for buf in (0.0, 0.003, 0.01):
        pos = []; done = set()
        for i in range(i1, len(d)):
            for z, f in enumerate((0.97, 0.985, 1.0)):
                if z not in done and H[i] >= lv[i] * f: done.add(z); pos.append((d.index[i].date(), max(O[i], lv[i] * f), SV[i-1] * (1 - 3 * (max(O[i], lv[i] * f) / pc[i] - 1))))
            if H[i] >= lv[i] * (1 + buf) and pos:
                S = max(O[i], lv[i] * (1 + buf)); out = SV[i-1] * (1 - 3 * (S / pc[i] - 1)); sh = sum(net(p[2], out) / 3 for p in pos); fill = TV[i-1] * (1 + 3 * (S / pc[i] - 1)); break
        stop = S / (1 + buf) * .99; res = None
        for e in range(i, len(d)):
            if (e > i and L[e] <= stop) or (e == i and C[e] <= stop): res = ("손절", d.index[e].date(), net(fill, TV[e-1] * (1 + 3 * (min(O[e], stop) / pc[e] - 1)) if e > i else TV[e])); break
            if H[e] >= hi[ps[j]]: res = ("전고점", d.index[e].date(), net(fill, TV[e-1] * (1 + 3 * (max(O[e], hi[ps[j]]) / pc[e] - 1)))); break
        ml = (L[i:e+1].min() / S - 1)
        print(f"{nm} 컷+{buf:.1%}: 숏 {[(str(p[0]), round(p[1])) for p in pos]} | 돌파 {d.index[i].date()} {S:,.0f} 숏 {sh*100:+.1f}% | 롱 {res[0]} {res[1]} {res[2]*100:+.1f}% (들고 있는 동안 지수 최저 {ml*100:+.1f}%)")
    
print("돌파 전 선에 가까웠던 최대", f"{(H[i1:i-10]/(sl*bar[i1:i-10]+c)-1).max()*100:+.1f}%")
pd.to_pickle(dict(end=str(x.index[-1].date()), start=str(x.index[0].date()), slope=sl, c0=c, rule=(am, hi[0], int(ps[j]))), f"{SP}/tl/lineH0.pkl")
