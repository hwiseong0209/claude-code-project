import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
SP = sys.argv[1]; [fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf") for f in "RB"]; plt.rcParams["font.family"] = "NanumSquareRound"
q = pd.read_pickle(f"{SP}/set2/sent.pkl")[1]; e, s, N = q["e"], q["s"], 260; D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["1995-01-01":]; W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna()
x = (W.iloc[e-N:e+12] * s).reset_index(drop=True); a = N - 60; INK = "#191919"; fig, ax = plt.subplots(figsize=(12, 6.75), dpi=200); ax.axvspan(N - .5, N + 12, color="#f3f3f3", zorder=0)
for k in range(a, len(x)):
    r = x.iloc[k]; c = "#00b894" if r.c >= r.o else "#ec4647"; ax.vlines(k, r.l, r.h, color=c, lw=1.3, zorder=2); ax.add_patch(plt.Rectangle((k-.34, min(r.o, r.c)), .68, max(abs(r.c-r.o), .8), color=c, zorder=2))
for z, c in zip(q["ls"], ("#8a6100", "#6b3fa0")):
    r = z[1]; f = lambda i: r[0] + r[1] * (i - r[2]); i0 = max(a, r[2]); ax.plot([i0, N + 11.5], [f(i0), f(N + 11.5)], color=c, lw=2, zorder=3)
def tag(i, y, t, dx, dy, c=INK): ax.annotate(t, (i, y), xytext=(dx, dy), textcoords="offset points", fontsize=12.5, color=INK, ha="center", arrowprops=dict(arrowstyle="-", color="#777777", lw=1), zorder=6); ax.plot(i, y, "o", ms=9, mfc="white", mec=INK, mew=2, zorder=5)
tag(N - 1, x.c[N-1], "매수 1,150", -70, 45); tag(N + 4, 1248, "익절 1,248", 6, 62); tag(N + 9, x.l[N+9], "안 팔았으면 여기서\n지지선이 깨짐", -100, -45)
ax.text(N + .2, 1452, "결과", fontsize=12.5, color="#555555"); ax.set_xlim(a - 1, N + 12); ax.set_ylim(975, 1490); ax.set_xticks([]); ax.grid(axis="y", color="#e6e6e6", lw=.8); ax.set_axisbelow(True)
for z in ("top", "right"): ax.spines[z].set_visible(False)
for z in ("left", "bottom"): ax.spines[z].set_color("#cccccc")
ax.tick_params(colors="#666666", labelsize=11); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")); ax.set_title("1번 결과: 2008년 7월 11일 매수, 8월 11일 익절 (주봉)", loc="left", fontsize=14, fontweight="bold", color=INK)
fig.tight_layout(); fig.savefig(f"{SP}/set2/result_1.png", facecolor="white")
