import sys, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
SP = sys.argv[1]
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"
D = pd.read_pickle(f"{SP}/tp/ixic_daily.pkl"); W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna()
k = W.index.searchsorted(pd.Timestamp("2023-02-03")) + 1; x = W.iloc[k - 260:k + 13]; A, B = pd.read_pickle(f"{SP}/tl/lineH.pkl"), pd.read_pickle(f"{SP}/tl/lineH2.pkl"); s = 190
fig, ax = plt.subplots(figsize=(12, 6.75), dpi=200)
for i in range(s, len(x)):
    r = x.iloc[i]; col = "#00b894" if r.c >= r.o else "#ec4647"; ax.vlines(i, r.l, r.h, color=col, lw=1)
    ax.add_patch(plt.Rectangle((i - .36, min(r.o, r.c)), .72, max(abs(r.c - r.o), 6), color=col))
ax.plot([197, 270], [A["slope"] * b + A["c0"] for b in (197, 270)], color="#b3261e", lw=2.2); ax.plot([s, 273], [B["slope"] * b + B["c0"] for b in (s, 273)], color="#1f5fbf", lw=2.2)
ax.axvline(259.5, color="#191919", lw=1, ls=(0, (4, 3))); ax.text(259.1, 16250, "퀴즈가 끝난 곳", ha="right", fontsize=11, color="#191919")
ax.text(221, 14350, "내려오는 선", fontsize=12, color="#191919", fontweight="bold"); ax.text(203, 9750, "깨진 지지선 (올라오는 선)", fontsize=12, color="#191919", fontweight="bold")
ar = lambda c="#191919": dict(arrowstyle="-", color=c, lw=1)
ax.annotate("① 1/27 돌파 11,514\n숏 손절", xy=(258, 11514), xytext=(243.5, 13850), fontsize=12, color="#191919", arrowprops=ar(), ha="left")
ax.annotate("② 2/2 고점 12,270", xy=(259, 12270), xytext=(260.3, 14350), fontsize=12, color="#191919", arrowprops=ar())
ax.annotate("③ 3/6 선에 다시 닿음\n11,828", xy=(264, 11828), xytext=(264.5, 13050), fontsize=12, color="#191919", arrowprops=ar())
ax.annotate("④ 3/13 저점 10,983 (-8.5%)\n빨간 선 연장에서 반등", xy=(265, 10983), xytext=(261, 9850), fontsize=12, color="#191919", arrowprops=ar())
ax.annotate("⑤ 5/5\n12,235", xy=(272, 12235), xytext=(274, 12180), fontsize=12, color="#191919")
ax.set_xlim(s - 1, 279); ax.set_ylim(9300, 16700); ax.set_xticks([x.index.searchsorted(pd.Timestamp(t)) for t in ("2022-01-01", "2022-07-01", "2023-01-01", "2023-05-01")]); ax.set_xticklabels(["2022.1", "2022.7", "2023.1", "2023.5"])
ax.set_title("퀴즈 H 정답: 맞고 떨어졌다가 13주 뒤엔 제자리", loc="left", fontsize=14, fontweight="bold", color="#191919"); ax.grid(axis="y", color="#e6e6e6", lw=.8); ax.set_axisbelow(True)
for z in ("top", "right"): ax.spines[z].set_visible(False)
for z in ("left", "bottom"): ax.spines[z].set_color("#cccccc")
ax.tick_params(colors="#666666", labelsize=11); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")); fig.tight_layout(); fig.savefig(f"{SP}/tl/quiz_H_grade.png", facecolor="white")
