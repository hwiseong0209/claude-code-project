import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm; from matplotlib.patches import Rectangle; SP = sys.argv[1]
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"
x = pd.read_pickle(f"{SP}/day/les.pkl"); D = pd.read_pickle(f"{SP}/day/bars5.pkl")[("SOXL", "5m")].resample("30min").agg(dict(o="first", h="max", l="min", c="last")).dropna()
r = x[(x.cap == 1) & (x.tk == "SOXL") & (x.iv == "30m") & (x.sig == pd.Timestamp("2025-08-11 08:00", tz="America/New_York"))].iloc[0]; i, m, k, j = int(r.i), int(r.m), int(r.k), int(r.j); H_ = r.top - r.bot; tp = r.et + 2 * H_
e = next(q for q in range(j + 1, len(D)) if D.h.iloc[q] >= tp); print("FVG", r.bot, r.top, "높이", H_, "매수", r.et, "익절", tp, "손절", r.zb, D.index[j], "->", D.index[e], "그 사이 최저 종가", D.c.iloc[j:e+1].min(), "최저", D.l.iloc[j:e+1].min(), f"{(tp/r.et-1)*100-.2:+.2f}%")
a, b = k - 12, e + 10; V = D.iloc[a:b]; E = len(V); lo, hi = V.l.min(), V.h.max(); pad = hi - lo; fig, ax = plt.subplots(figsize=(11, 7), dpi=160); fig.patch.set_facecolor("white")
ax.add_patch(Rectangle((i - a - .5, r.bot), E - i + a + .5, H_, color="#2a9d5c", alpha=.2, lw=0)); ax.add_patch(Rectangle((k - a - .5, r.zb), E - k + a + .5, r.zt - r.zb, color="#e39a1c", alpha=.26, lw=0))
for n, q in enumerate(V.itertuples()): co = "#d6403a" if q.c >= q.o else "#2f6fd0"; ax.plot([n, n], [q.l, q.h], color=co, lw=1.4, zorder=3); ax.add_patch(Rectangle((n - .36, min(q.o, q.c)), .72, max(abs(q.c - q.o), pad * .002), color=co, zorder=3))
kk, mm = D.iloc[k], D.iloc[m]; ax.add_patch(Rectangle((k - a - .7, min(kk.l, mm.l) - pad * .008), 2.4, max(kk.h, mm.h) - min(kk.l, mm.l) + pad * .016, fill=False, ec="#111", lw=1.7, zorder=4)); L_ = [(f"매수 {r.et:.2f}", r.et, "#111"), (f"손절 {r.zb:.2f}", r.zb, "#2f6fd0"), (f"익절 {tp:.2f}", tp, "#d6403a")]
for t, y, co in L_: ax.plot([j - a, E], [y, y], color=co, lw=1.3, ls="--", zorder=2)
def br(X0, y0, y1, t, co): ax.annotate("", (X0, y1), xytext=(X0, y0), arrowprops=dict(arrowstyle="<->", color=co, lw=2), zorder=6); ax.text(X0 + .5, (y0 + y1) / 2, t, color=co, fontsize=13, weight="bold", va="center", zorder=7, bbox=dict(fc="white", ec="none", alpha=.85, pad=1.5))
br(i - a + 8.5, r.bot, r.top, f"FVG 높이 {H_:.2f}", "#1d7a45"); br(j - a + 5, r.et, r.et + H_, "한 배", "#d6403a"); br(j - a + 5, r.et + H_, tp, "두 배", "#d6403a")
L_ += [("오더블럭", (r.zb + r.zt) / 2, "#a86c08")]; L_.sort(key=lambda t: t[1]); ys = [t[1] for t in L_]; g = pad * .05
for _ in range(300):
    for z in range(len(ys) - 1):
        if ys[z+1] - ys[z] < g: q = (g - (ys[z+1] - ys[z])) / 2; ys[z] -= q; ys[z+1] += q
for (t, _, co), y in zip(L_, ys): ax.text(E + .8, y, t, color=co, va="center", fontsize=14, weight="bold")
ax.set_xlim(-1, E * 1.2); ax.set_ylim(min(lo, *ys) - pad * .06, hi + pad * .06); s_ = max(1, E // 6); ax.set_xticks(range(0, E, s_)); ax.set_xticklabels([V.index[z].strftime("%m/%d %H:%M") for z in range(0, E, s_)], fontsize=10); ax.set_title("속슬 30분봉 롱, 익절은 매수가에서 FVG 높이의 두 배", fontsize=17, loc="left", pad=12); [ax.spines[z].set_visible(False) for z in ("top", "right")]; ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True); fig.tight_layout(); fig.savefig(f"{SP}/day/tp2_pic.png")
