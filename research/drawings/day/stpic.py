import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm; from matplotlib.patches import Rectangle; SP = sys.argv[1]
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"; ny = "America/New_York"
x = pd.read_pickle(f"{SP}/day/les.pkl"); y = pd.read_pickle(f"{SP}/day/stp2.pkl"); D = pd.read_pickle(f"{SP}/day/bars5.pkl")[("SOXL", "5m")].resample("10min").agg(dict(o="first", h="max", l="min", c="last")).dropna()
r = x[(x.cap == 1) & (x.tk == "SOXL") & (x.iv == "10m") & (x.sig == pd.Timestamp("2025-03-12 08:30", tz=ny))].iloc[0]; q = y[(y.tk == "SOXL") & (y.iv == "10m") & (y.sig == r.sig)].iloc[0]; i, m, k, j = int(r.i), int(r.m), int(r.k), int(r.j); ns = r.zb - .5 * q.atr; tp = q.tpF
e = next(z for z in range(j + 1, len(D)) if D.h.iloc[z] >= tp); print("새 손절", ns, "그 사이 최저", D.l.iloc[j:e+1].min(), D.l.iloc[j:e+1].idxmin(), "익절", tp, D.index[e], f"{(tp/q.px-1)*100-.2:+.2f}%")
a, b = k - 8, e + 14; V = D.iloc[a:b]; E = len(V); lo, hi = min(V.l.min(), ns), V.h.max(); pad = hi - lo; fig, ax = plt.subplots(figsize=(11, 7), dpi=160); fig.patch.set_facecolor("white")
ax.add_patch(Rectangle((i - a - .5, r.bot), E - i + a + .5, r.top - r.bot, color="#2a9d5c", alpha=.2, lw=0)); ax.add_patch(Rectangle((k - a - .5, r.zb), E - k + a + .5, r.zt - r.zb, color="#e39a1c", alpha=.26, lw=0))
for n, z in enumerate(V.itertuples()): co = "#d6403a" if z.c >= z.o else "#2f6fd0"; ax.plot([n, n], [z.l, z.h], color=co, lw=1.4, zorder=3); ax.add_patch(Rectangle((n - .36, min(z.o, z.c)), .72, max(abs(z.c - z.o), pad * .002), color=co, zorder=3))
L_ = [(f"매수 {q.px:.2f}", q.px, "#111", "--"), (f"원래 손절 {r.zb:.2f}", r.zb, "#8a8a8a", ":"), (f"새 손절 {ns:.2f}", ns, "#2f6fd0", "--"), (f"익절 {tp:.2f}", tp, "#d6403a", "--")]
for t, v, co, s in L_: ax.plot([j - a, E], [v, v], color=co, lw=1.4, ls=s, zorder=2)
w = int(np.argmin(D.l.values[j:e+1])) + j - a; ax.annotate("긴 꼬리", (w, V.l.iloc[w]), xytext=(w - 11, lo + pad * .02), fontsize=14, weight="bold", color="#333", va="center", arrowprops=dict(arrowstyle="->", color="#333", lw=1.4)); ax.text(i - a + 2, r.top - pad * .02, "FVG", color="#1d7a45", fontsize=13, weight="bold", va="top"); ax.text(k - a - .3, r.zb - pad * .012, "오더블럭", color="#a86c08", fontsize=12, weight="bold", va="top")
L_.sort(key=lambda t: t[1]); ys = [t[1] for t in L_]; g = pad * .05
for _ in range(300):
    for z in range(len(ys) - 1):
        if ys[z+1] - ys[z] < g: h = (g - (ys[z+1] - ys[z])) / 2; ys[z] -= h; ys[z+1] += h
for (t, _, co, _), v in zip(L_, ys): ax.text(E + .5, v, t, color=co, va="center", fontsize=14, weight="bold")
ax.set_xlim(-1, E * 1.2); ax.set_ylim(min(lo, *ys) - pad * .06, hi + pad * .06); s_ = max(1, E // 6); ax.set_xticks(range(0, E, s_)); ax.set_xticklabels([V.index[z].strftime("%m/%d %H:%M") for z in range(0, E, s_)], fontsize=10); ax.set_title("4번 속슬 10분봉 롱, 손절선을 조금 내린 경우", fontsize=17, loc="left", pad=12); [ax.spines[z].set_visible(False) for z in ("top", "right")]; ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True); fig.tight_layout(); fig.savefig(f"{SP}/day/stp_pic.png")
