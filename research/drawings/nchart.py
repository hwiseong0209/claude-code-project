import sys, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
SP = sys.argv[1]
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"; INK = "#191919"; RED, BLUE, GOLD = "#b3261e", "#1f5fbf", "#8a6100"
D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl"); W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna()
def ln(a, b, f="l"):
    v = W[f]; ia, ib = W.index.get_loc(pd.Timestamp(a)), W.index.get_loc(pd.Timestamp(b)); m = (v.iloc[ib] - v.iloc[ia]) / (ib - ia); return lambda t: v.iloc[ia] + m * (pd.Timestamp(t) - W.index[ia]).days / 7
def base(x, pad, ylim, title, ticks):
    fig, ax = plt.subplots(figsize=(12, 6.75), dpi=200)
    for i in range(len(x)):
        r = x.iloc[i]; col = "#00b894" if r.c >= r.o else "#ec4647"; ax.vlines(i, r.l, r.h, color=col, lw=1)
        ax.add_patch(plt.Rectangle((i - .36, min(r.o, r.c)), .72, max(abs(r.c - r.o), (ylim[1] - ylim[0]) * .0008), color=col))
    ax.set_xlim(-1, len(x) + pad); ax.set_ylim(*ylim); ax.set_xticks([x.index.searchsorted(pd.Timestamp(t)) for t in ticks]); ax.set_xticklabels([f"{pd.Timestamp(t).year}.{pd.Timestamp(t).month}" for t in ticks])
    ax.set_title(title, loc="left", fontsize=14, fontweight="bold", color=INK); ax.grid(axis="y", color="#e6e6e6", lw=.8); ax.set_axisbelow(True)
    for z in ("top", "right"): ax.spines[z].set_visible(False)
    for z in ("left", "bottom"): ax.spines[z].set_color("#cccccc")
    ax.tick_params(colors="#666666", labelsize=11); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")); return fig, ax
note = lambda ax, s, xy, xt, ha="left": ax.annotate(s, xy=xy, xytext=xt, fontsize=12, color=INK, ha=ha, arrowprops=dict(arrowstyle="-", color=INK, lw=1))
x = D["2022-08-15":"2023-05-05"]; p = lambda t: x.index.get_loc(pd.Timestamp(t)); B, A, T = ln("2018-12-28", "2022-06-17"), ln("2020-03-27", "2022-06-17"), ln("2021-11-26", "2022-08-19", "h"); n = len(x)
fig, ax = base(x, 27, (9900, 13500), "퀴즈 H 일봉: 저항선 세 개를 겹쳐 보면", ("2022-09-01", "2022-11-01", "2023-01-02", "2023-03-01", "2023-05-01"))
for f, col, s, i0 in ((B, BLUE, "2018년 저점에서 온 선", 0), (A, RED, "2020년 저점에서 온 선", 0)):
    ax.plot([i0, n - 1], [f(x.index[i0]), f(x.index[-1])], color=col, lw=2); ax.text(n + 1, f(x.index[-1]), s, fontsize=11.5, color=INK, va="center")
ax.plot([p("2022-08-16"), p("2023-03-31")], [T("2022-08-16"), T("2023-03-31")], color=GOLD, lw=2); ax.text(p("2022-10-05"), 12720, "꼭지에서 내려오는 선", fontsize=11.5, color=INK)
note(ax, "12/13 고점 11,572\n2주 뒤 -12%", (p("2022-12-13"), 11572), (p("2022-12-13") - 4, 12480), "center"); note(ax, "3/6 고점 11,828 (선 11,834)\n1주 뒤 -7%", (p("2023-03-06"), 11828), (p("2023-03-06") - 3, 12900), "center")
note(ax, "2/2 뚫었다가\n2/21 다시 아래로", (p("2023-02-02"), 12270), (p("2023-02-02") - 12, 13150), "center"); note(ax, "10,207", (p("2022-12-28"), 10207), (p("2022-12-28") - 8, 10020), "right"); note(ax, "10,983", (p("2023-03-13"), 10983), (p("2023-03-13") - 3, 10420), "center")
fig.tight_layout(); fig.savefig(f"{SP}/tl/quiz_H_nres.png", facecolor="white"); plt.close(fig)
x = W["2025-01-03":]; n = len(x); q = lambda t: x.index.get_loc(pd.Timestamp(t)); L1, L2 = ln("2025-04-11", "2026-04-03"), ln("2026-04-03", "2026-07-31"); fut = x.index[-1] + pd.Timedelta(weeks=5)
fig, ax = base(x, 14, (14000, 31000), "지금 나스닥 주봉: 1차 저항과 2차 저항", ("2025-01-03", "2025-07-01", "2026-01-01", "2026-07-01", "2026-12-01"))
for f, col, a, b in ((L1, BLUE, "2025-04-11", "2026-04-03"), (L2, RED, "2026-04-03", "2026-07-31")):
    ax.plot([q(a), n + 4], [f(a), f(fut)], color=col, lw=2); ax.plot([q(a), q(b)], [f(a), f(b)], "o", ms=9, mfc="white", mec=col, mew=2, zorder=5)
ax.plot([q("2026-10-09"), n + 4], [27723] * 2, color=GOLD, lw=1.6, ls=(0, (5, 3)))
d = "2026-12-22"
for y, s in ((L1(fut), f"1차 저항\n오늘 {L1(d):,.0f}"), (27723, "전고점\n27,723"), (L2(fut) , f"2차 저항\n오늘 {L2(d):,.0f}")): ax.text(n + 5, y, s, fontsize=11.5, color=INK, va="center")
note(ax, "지금 25,017", (n - 1, 25017), (n + 1, 22800)); fig.tight_layout(); fig.savefig(f"{SP}/tl/now_nres.png", facecolor="white"); print(round(L1(d)), round(L2(d)), f"{L2(d)/25017-1:.1%}", f"{27723/25017-1:.1%}")
print("12/13", round(D.h["2022-12-13"]), round(D.l["2022-12-13":"2023-01-10"].min()), D.l["2022-12-13":"2023-01-10"].idxmin().date(), D.l["2022-12-13":"2023-01-10"].min() / D.h["2022-12-13"] - 1, "| 3/6", D.l["2023-03-06":"2023-03-31"].min() / D.h["2023-03-06"] - 1)
