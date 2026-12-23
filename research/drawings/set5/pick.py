import sys, itertools, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/sf"); import run as R
src = open(f"{SP}/set1/gen.py").read(); exec("\n".join(l for l in src.split("\n") if ("font" in l and "fontsize" not in l)), globals())
wk = lambda n: pd.Timedelta(weeks=n); c = pd.read_pickle(f"{SP}/sf/cand.pkl"); c = c[c["sup"].map(lambda s: s is not None)]; LB = 104; rng = np.random.default_rng()
bad = lambda a, b: b - wk(LB) < a + wk(26) and a < b                          # a의 뒤 26주가 b 그림에 보임
J = list(c.index); rng.shuffle(J); got = []
E = c.end.to_dict()
ok = lambda z: not any(bad(E[p], E[q]) for p, q in itertools.permutations(z, 2)) and all(abs((E[p] - E[q]).days) > 200 for p, q in itertools.combinations(z, 2))
vis = {}
for j in J:
    r = c.loc[j]; W = R.load(SP, r.t)[1]; e = r.i + 1; H, L = W.h.values, W.l.values; vis[j] = sum(1 for i in range(max(4, e-LB+1), e-4) for p, ex in ((H[i], H[i-4:i+5].max()), (L[i], L[i-4:i+5].min())) if p == ex and abs(p / r["sup"][1] - 1) <= .02)
J = [j for j in J if vis[j] >= 2 and E[j] < pd.Timestamp("2025-06-01")]; best = []
for m in (3, 2, 1):
    best = [z for z in itertools.combinations(J, m) if ok(z)]
    if best: break
print("후보", len(J), "가능한 조합", len(best), "개수", m); z = best[rng.integers(len(best))]
out = {}
for n, j in zip((10, 11, 12), z):
    r = c.loc[j]; D, W, LN = R.load(SP, r.t); e = r.i + 1; x = W.iloc[e-LB+1:e+1]; s = 1000 * rng.uniform(1.2, 3) / x.c.iloc[-1]; sup = r["sup"][1]; out[n] = dict(r=r.to_dict(), s=s, end=r.end)
    fig, ax = plt.subplots(figsize=(13.4, 7.4), dpi=150); X = np.arange(len(x)); o, h, l, cl = (x[k].values * s for k in "ohlc"); up = cl >= o; col = np.where(up, "#0ab39c", "#ef4444"); ax.vlines(X, l, h, color=col, lw=1.1); ax.bar(X, np.maximum(np.abs(cl - o), h.max() * 4e-4), bottom=np.minimum(o, cl), width=.72, color=col)
    H, L = W.h.values, W.l.values; sw = [(i, p) for i in range(max(4, e-LB+1), e - 4) for p, ex in ((H[i], H[i-4:i+5].max()), (L[i], L[i-4:i+5].min())) if p == ex and abs(p / sup - 1) <= .02]
    x0 = min([i for i, _ in sw], default=e - 60) - (e - LB + 1); N = len(x); ax.plot([max(0, x0), N + 3], [sup * s] * 2, color="#6b3fa0", lw=2); ax.scatter([i - (e-LB+1) for i, _ in sw], [p * s for _, p in sw], s=70, facecolor="white", edgecolor="#6b3fa0", lw=2, zorder=5)
    ax.fill_between([N - 2.5, N + 14], r.bot * s, r.top * s, color="#2a78d6", alpha=.22, lw=0); fmt = lambda v: f"{v*s:,.0f}"
    ys = sorted([[(r.top + r.bot) / 2 * s, f"FVG {fmt(r.bot)}~{fmt(r.top)}", "#1c5cab"], [sup * s, f"지지대 {fmt(sup)}", "#4a2a78"]]); g = (h.max() - l.min()) * .035
    if ys[1][0] - ys[0][0] < g: m = (ys[0][0] + ys[1][0]) / 2; ys[0][0], ys[1][0] = m - g / 2, m + g / 2
    for y, t, k in ys: ax.text(N + 14.8, y, t, va="center", fontsize=13, color="#222")
    ax.set_xlim(-2, N + 38); ax.set_xticks([]); ax.grid(axis="y", color="#e5e5e5", lw=.8); ax.set_axisbelow(True); [ax.spines[k].set_visible(False) for k in ("top", "right", "left")]; ax.tick_params(axis="y", length=0, labelsize=11, labelcolor="#666"); ax.yaxis.set_major_formatter(lambda v, p: f"{v:,.0f}")
    ax.set_title(f"{n}번 (주봉 2년, 미국 지수, 이름과 날짜, 가격은 가림)", loc="left", fontsize=15); fig.tight_layout(); fig.savefig(f"{SP}/sf/week_{n}.png"); plt.close(fig)
    print(n, "지금", fmt(W.c.iloc[e]), "FVG", fmt(r.bot), fmt(r.top), "지지대", fmt(sup), "닿은 곳", len(sw), "첫캔들 저점", fmt(r.st))
pd.to_pickle(out, f"{SP}/sf/sent.pkl")
from PIL import Image
ims = [Image.open(f"{SP}/sf/week_{n}.png").resize((1100, 607)) for n in out]; M = Image.new("RGB", (1100, 607 * len(out)), "white"); [M.paste(im, (0, 607 * i)) for i, im in enumerate(ims)]; M.save(f"{SP}/sf/check.png")
D, w, LN = R.load(SP, "IXIC"); print(w.tail(4).round(0)); print(D.tail(6).round(0))
