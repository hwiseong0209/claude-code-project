import sys, json, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
from PIL import Image
SP, tag = sys.argv[1], "E"
src = open(f"{SP}/tl/tq_sim.py").read(); exec(src[:src.index("def run(")])        # daily()
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"
key = json.load(open(f"{SP}/tl/quiz_{tag}_key.json")); D = pd.read_pickle(f"{SP}/tl/quiz_{tag}_daily.pkl")
W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna()
k = W.index.searchsorted(pd.Timestamp(key["end"]), side="right"); x = W.iloc[k - 260:k]; n = len(x); tE = x.index[-1]
fig, ax = plt.subplots(figsize=(12, 6.75), dpi=200)
for i in range(n):
    ax.vlines(i, x.l.iloc[i], x.h.iloc[i], lw=0.8)
    ax.add_patch(plt.Rectangle((i - 0.36, min(x.o.iloc[i], x.c.iloc[i])), 0.72, max(abs(x.c.iloc[i] - x.o.iloc[i]), x.c.iloc[i] * 0.0004)))
ax.set_xlim(-2, n + 16); ax.set_title(f"작도 연습 {tag} · 나스닥종합 주봉 {n}개 (날짜 가림, 오른쪽 빈칸 = 다음 13주)", loc="left", fontsize=13, fontweight="bold")
ax.set_xticks([]); ax.tick_params(labelsize=10); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
fig.tight_layout(); fig.canvas.draw(); H = fig.get_size_inches()[1] * fig.dpi
inv = lambda P: ax.transData.inverted().transform(np.c_[P[:, 0] * 1.2, H - P[:, 1] * 1.2])
print("축 검증: y=844 →", round(inv(np.array([[1000, 844]]))[0, 1]), "(2,000), y=1078 →", round(inv(np.array([[1000, 1078]]))[0, 1]), "(1,000)")
im = np.asarray(Image.open(f"{SP}/tl/up/mark{tag}.png").convert("RGB")).astype(int)
o = np.asarray(Image.open(f"{SP}/tl/quiz_{tag}.png").convert("RGB").resize((im.shape[1], im.shape[0]))).astype(int)
red = (im[:, :, 0] > 140) & (im[:, :, 1] < 90) & (im[:, :, 2] < 90) & (np.abs(im - o).sum(2) > 60)
ys, xs = np.nonzero(red); pts = {}
for px, py in zip(xs, ys): pts.setdefault(px, []).append(py)
P = np.array([(px, np.median(v)) for px, v in sorted(pts.items()) if len(v) >= 4]); B = inv(P)
sel = B[:, 0] >= B[-1, 0] - 50; cf = np.polyfit(B[sel, 0], B[sel, 1], 2); res = B[sel, 1] - np.polyval(cf, B[sel, 0])
print(f"선: 봉 {B[0,0]:.0f} {B[0,1]:,.0f} → 봉 {B[-1,0]:.0f} {B[-1,1]:,.0f} | 끝부분 2차식 오차 ±{np.abs(res).max():.0f}")
line = lambda t: np.polyval(cf, (n - 1) + (pd.Timestamp(t) - tE).days / 7)
print(f"문제 구간 {x.index[0].date()} ~ {tE.date()} | 마지막 종가 {x.c.iloc[-1]:,.0f} | 그때 선 {line(tE):,.0f} ({x.c.iloc[-1]/line(tE)-1:+.1%}) | 시작 바닥 {x.l.idxmin().date()} {x.l.min():,.0f}")
pd.to_pickle(dict(cf=cf, n=n, tE=tE), f"{SP}/tl/up/line{tag}.pkl")
a0, a1 = tE - pd.Timedelta(days=200), tE + pd.Timedelta(days=600)
I = daily("%5EIXIC", str(a0.date()), str(a1.date())); 
try: T = daily("TQQQ", str(a0.date()), str(a1.date()))
except Exception: T = pd.DataFrame()
I = I[I.index > tE]; print("TQQQ 데이터:", "있음" if len(T) else "없음 (2010년 상장 전) → 3배 합성")
if not len(T):                                  # 합성: 지수 일간 x3 - 연 1% 비용, 시가는 전일 종가 x (1+3x 갭)
    pc = np.r_[x.c.iloc[-1], I.c.values[:-1]]; r = I.c.values / pc - 1
    tc = 100 * np.cumprod(1 + 3 * r - 0.01 / 252); tpc = np.r_[100, tc[:-1]]
    T = pd.DataFrame(dict(c=tc, o=tpc * (1 + 3 * (I.o.values / pc - 1))), index=I.index)
lv = [1990, 1945, 1900]; buys, done, stop = [], set(), None
pcs = np.r_[x.c.iloc[-1], I.c.values[:-1]]
for i, (t, r) in enumerate(I.iterrows()):
    tp = T.c.iloc[i - 1] if i else T.o.iloc[0] / (1 + 3 * (r.o / pcs[0] - 1)); pc = pcs[i]
    fill = lambda L: T.o.iloc[i] if r.o <= L else tp * (1 + 3 * (L / pc - 1))
    S = line(t) * 0.99
    for j, L in enumerate(lv):
        if j not in done and L > S and r.l <= L: done.add(j); buys.append((t, L, fill(L)))
    if buys and r.l <= S: stop = (t, S, fill(S)); break
avg = np.mean([p for *_, p in buys])
for t, L, p in buys: print(f"  매수 {t:%Y-%m-%d} 지수 {L:,.0f} 이하 → TQQQ {p:.2f}")
print(f"  평단 {avg:.2f} ({len(buys)}/3 체결)")
end13 = tE + pd.Timedelta(weeks=13); w = T.c[buys[0][0]:end13]
if stop:
    pk = T.c[buys[0][0]:stop[0]]
    print(f"  컷 {stop[0]:%Y-%m-%d} 지수 {stop[1]:,.0f}(선 -1%) → TQQQ {stop[2]:.2f} ({stop[2]/avg-1:+.1%}) | 그 전 최고 종가 {pk.max()/avg-1:+.1%}")
z = T.c[buys[0][0]:]; print(f"  컷 안 했으면: 13주 뒤 {w.iloc[-1]/avg-1:+.1%}, 최저 {z[:end13].min()/avg-1:+.1%} | 1년 뒤 {z[:buys[0][0] + pd.Timedelta(days=365)].iloc[-1]/avg-1:+.1%}")
print(f"  지수: 13주 최저 {I.l[:end13].min():,.0f} ({I.l[:end13].idxmin():%m/%d}), 13주 뒤 종가 {I.c[:end13].iloc[-1]:,.0f}")
