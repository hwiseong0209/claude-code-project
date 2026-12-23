import sys, json, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.font_manager as fm; from PIL import Image
SP, IMG = sys.argv[1:3]; FEE = 0.001; KEY = json.load(open(f"{SP}/tl/quiz_H_key.json"))
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"
D = pd.read_pickle(f"{SP}/tp/ixic_daily.pkl"); W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna()
k = W.index.searchsorted(pd.Timestamp(KEY["end"])) + 1; x = W.iloc[k - 260:k]; n = 260; assert abs(x.c.iloc[-1] - KEY["last_close"]) < 1
fig, ax = plt.subplots(figsize=(12, 6.75), dpi=200)
for i in range(n):
    ax.vlines(i, x.l.iloc[i], x.h.iloc[i], lw=0.8)
    ax.add_patch(plt.Rectangle((i - 0.36, min(x.o.iloc[i], x.c.iloc[i])), 0.72, max(abs(x.c.iloc[i] - x.o.iloc[i]), x.c.iloc[i] * 0.0004)))
ax.set_xlim(-2, n + 16); ax.set_title("작도 연습 H · 나스닥종합 주봉 260개 (날짜 가림, 오른쪽 빈칸 = 다음 13주)", loc="left", fontsize=13, fontweight="bold")
ax.set_xticks([]); ax.tick_params(labelsize=10); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")); fig.tight_layout(); fig.canvas.draw()
im = np.asarray(Image.open(IMG).convert("RGB")).astype(int); hh, ww = im.shape[:2]; s = 2400 / ww
m = (abs(im[..., 0] - 200) < 25) & (abs(im[..., 1] - 55) < 25) & (abs(im[..., 2] - 55) < 25); pts = []
for cx in range(1400, ww):
    ys = np.where(m[:, cx])[0]
    if len(ys) >= 8: pts.append(ax.transData.inverted().transform((cx * s, 1350 - np.median(ys) * s)))
pts = np.array(pts); plt.close(fig); f = pts[pts[:, 0] > 204]
sl, c = np.polyfit(f[:, 0], f[:, 1], 1); hi = x.h.values; pk = int(np.argmax(hi))
print("구간", x.index[0].date(), x.index[-1].date(), "꼭지 봉", pk, x.index[pk].date(), f"{hi[pk]:,.0f}", f"| 사용자 선 꼭지 위치 값 {sl*pk+c:,.0f} 기울기 {sl:.1f}/주 흔들림 {np.std(f[:,1]-(sl*f[:,0]+c)):.0f}")
ps = np.array([i for i in range(pk + 4, n - 4) if hi[i] == hi[i - 4:i + 5].max()]); q = (hi[ps] - hi[pk]) / (ps - pk); j = int(np.argmax(q)); am, ac = q[j], hi[pk] - q[j] * pk; tb = int(ps[j])
print("뒤 고점들", [(x.index[p].date().isoformat(), round(hi[p]), round(sl * p + c), round(am * p + ac)) for p in ps], "(날짜, 고점, 사용자선, 규칙선) 규칙 닿은 점", x.index[tb].date())
d = D["2022-01-01":"2024-12-31"]; bar = np.array([(t - x.index[0]).days / 7 for t in d.index]); ret = D.c.pct_change().reindex(d.index)
TV = ((1 + 3 * ret - .01 / 252).cumprod() * 100).values; SV = ((1 - 3 * ret - .01 / 252).cumprod() * 100).values
O, H, L, C = (d[z].values for z in "ohlc"); pc = np.r_[np.nan, C[:-1]]; net = lambda p, r: r * (1 - FEE) / (p * (1 + FEE)) - 1; di = lambda i: d.index[i].date().isoformat()
i1 = d.index.searchsorted(x.index[tb] + pd.Timedelta(weeks=4)); q13 = d.index.searchsorted(x.index[-1] + pd.Timedelta(weeks=13), side="right") - 1
for nm, (mm, cc) in dict(사용자선=(sl, c), 규칙선=(am, ac)).items():
    lv = mm * bar + cc
    for buf in (0.0, 0.003, 0.01):
        armed = True; i = i1; pos = {}; b = None; log = []; sh_all = 0
        while i < len(d):
            if C[i] <= lv[i] * 0.94 and not pos: armed = True
            if armed or pos:
                for z, r in enumerate((0.97, 0.985, 1.0)):
                    if z not in pos and H[i] >= lv[i] * r and b is None: p = max(O[i], lv[i] * r); pos[z] = (SV[i-1] * (1 - 3 * (p / pc[i] - 1)), di(i), round(p)); armed = False
            if H[i] >= lv[i] * (1 + buf): break
            if pos and b is None and C[i] < pc[i] and di(i) != min(v[1] for v in pos.values()): b = i
            elif pos and b is not None:
                r = sum((.5 * net(v[0], SV[b]) + .5 * net(v[0], SV[i])) / 3 for v in pos.values()); log.append((min(v[1] for v in pos.values()), len(pos), di(i), f"{r*100:+.1f}%")); sh_all += r; pos = {}; b = None
            i += 1
        S = max(O[i], lv[i] * (1 + buf)); out = SV[i-1] * (1 - 3 * (S / pc[i] - 1)); r = sum((net(v[0], out) if b is None else .5 * net(v[0], SV[b]) + .5 * net(v[0], out)) / 3 for v in pos.values())
        fill = TV[i-1] * (1 + 3 * (S / pc[i] - 1)); st = lv[i] * .99; tgt = hi[tb]; res = None
        for e in range(i, len(d)):
            if (e > i and L[e] <= st) or (e == i and C[e] <= st): res = ("손절", di(e), net(fill, TV[e-1] * (1 + 3 * (min(O[e], st) / pc[e] - 1)) if e > i else TV[e])); break
            if H[e] >= tgt: res = ("전고점", di(e), net(fill, TV[e-1] * (1 + 3 * (max(O[e], tgt) / pc[e] - 1)))); break
        z13 = net(fill, TV[q13]) if d.index[e] > d.index[q13] else None
        print(f"{nm} 컷+{buf:.1%}: 먼저 끝난 숏 {log} | 마지막 숏 {[(v[1], v[2]) for v in pos.values()]} → 돌파 {di(i)} {S:,.0f} {r*100:+.1f}% | 롱 {res[0]} {res[1]} {res[2]*100:+.1f}% (목표 {tgt:,.0f}, 손절선 {st:,.0f}, 13주 뒤 평가 {'' if z13 is None else f'{z13*100:+.1f}%'}, 중간 지수 최저 {(np.r_[S, L[i+1:e+1]].min()/S-1)*100:+.1f}%)")
print("퀴즈 끝", KEY["end"], f"{x.c.iloc[-1]:,.0f}", "13주 최저/최고/끝", [round(v) for v in (L[d.index.searchsorted(x.index[-1]) + 1:q13+1].min(), H[d.index.searchsorted(x.index[-1]) + 1:q13+1].max(), C[q13])], di(q13))
pd.to_pickle(dict(end=KEY["end"], slope=sl, c0=c, rule=(am, ac, pk, tb)), f"{SP}/tl/lineH.pkl")
