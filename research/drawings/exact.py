"""꼬리 끝과 꼬리 끝을 정확히 이은 직선으로 다시 그리기: 퀴즈 H, 지금 나스닥"""
import sys, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
SP = sys.argv[1]
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"; INK = "#191919"
D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl"); W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna(); P = lambda s: W.index.get_loc(pd.Timestamp(s))
def base(i0, i1, pad, ylim, title, ticks):
    fig, ax = plt.subplots(figsize=(12, 6.75), dpi=200)
    for i in range(i0, i1):
        r = W.iloc[i]; col = "#00b894" if r.c >= r.o else "#ec4647"; ax.vlines(i, r.l, r.h, color=col, lw=1)
        ax.add_patch(plt.Rectangle((i - .36, min(r.o, r.c)), .72, max(abs(r.c - r.o), (ylim[1] - ylim[0]) * .0008), color=col))
    ax.set_xlim(i0 - 1, i1 + pad); ax.set_ylim(*ylim); t = [W.index.searchsorted(pd.Timestamp(x)) for x in ticks]; ax.set_xticks(t); ax.set_xticklabels([f"{pd.Timestamp(x).year}.{pd.Timestamp(x).month}" for x in ticks])
    ax.set_title(title, loc="left", fontsize=14, fontweight="bold", color=INK); ax.grid(axis="y", color="#e6e6e6", lw=.8); ax.set_axisbelow(True)
    for z in ("top", "right"): ax.spines[z].set_visible(False)
    for z in ("left", "bottom"): ax.spines[z].set_color("#cccccc")
    ax.tick_params(colors="#666666", labelsize=11); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")); return fig, ax
def tip(ax, a, b, col, end, side):
    f = W.h if side == "h" else W.l; m = (f.iloc[b] - f.iloc[a]) / (b - a); g = lambda x: f.iloc[a] + m * (x - a)
    ax.plot([a, end], [g(a), g(end)], color=col, lw=2); ax.plot([a, b], [g(a), g(b)], "o", ms=10, mfc="white", mec=col, mew=2.2, zorder=5); return g
def note(ax, s, xy, xt, ha="left"): ax.annotate(s, xy=xy, xytext=xt, fontsize=12, color=INK, ha=ha, arrowprops=dict(arrowstyle="-", color=INK, lw=1))
k = P("2023-02-03"); fig, ax = base(k - 259, k + 14, 4, (5700, 17100), "퀴즈 H: 꼬리 끝끼리 정확히 이은 선", ("2019-01-01", "2020-01-01", "2021-01-01", "2022-01-01", "2023-01-01"))
r = tip(ax, P("2021-11-26"), P("2022-08-19"), "#b3261e", k + 13, "h"); u = tip(ax, P("2018-12-28"), P("2022-06-17"), "#1f5fbf", k + 13, "l")
ax.axvline(k + .5, ymax=.78, color=INK, lw=1, ls=(0, (4, 3)))
note(ax, "꼭지 꼬리 16,212", (P("2021-11-26"), 16212), (P("2021-11-26") - 14, 16650), "right"); note(ax, "반등 고점 꼬리 13,181", (P("2022-08-19"), 13181), (P("2022-08-19") - 11, 15900))
note(ax, "저점 꼬리 6,190", (P("2018-12-28"), 6190), (P("2018-12-28") + 9, 6050)); note(ax, "저점 꼬리 10,565", (P("2022-06-17"), 10565), (P("2022-06-17") - 12, 8500), "center")
note(ax, "1/26 돌파\n선 11,358", (P("2023-01-27"), r(P("2023-01-27"))), (k - 3, 7300), "right"); note(ax, "3/13 저점\n10,983", (k + 6, 10983), (k + 4.5, 8700), "left")
fig.tight_layout(); fig.savefig(f"{SP}/tl/quiz_H_exact.png", facecolor="white"); plt.close(fig)
n = len(W); fig, ax = base(P("2025-01-03"), n, 9, (14000, 28900), "지금 나스닥 주봉 (12/21 종가까지): 꼬리 끝끼리 이은 선", ("2025-01-01", "2025-07-01", "2026-01-01", "2026-07-01", "2026-12-01"))
g = tip(ax, P("2025-04-11"), P("2026-04-03"), "#1f5fbf", n + 5, "l"); d0 = W.index[-1]; gd = lambda t: g(n - 1 + (pd.Timestamp(t) - d0).days / 7)
note(ax, "저점 꼬리 14,784", (P("2025-04-11"), 14784), (P("2025-04-11") + 7, 14600)); note(ax, "저점 꼬리 20,690", (P("2026-04-03"), 20690), (P("2026-04-03") + 4, 19300))
note(ax, "꼭지 꼬리 27,723", (P("2026-10-09"), 27723), (P("2026-10-09") - 4, 28350), "right"); note(ax, "11/20 주\n저점 22,513", (P("2026-11-20"), 22513), (P("2026-11-20") - 5, 20700), "center")
note(ax, f"지금 25,017\n선 {gd('2026-12-21'):,.0f}", (n - 1, 25017), (n + 1.2, 22600)); fig.tight_layout(); fig.savefig(f"{SP}/tl/now_exact.png", facecolor="white")
for t in ("2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23", "2026-12-31"): print(t, round(gd(t)))
z = D["2026-11-16":]; print(pd.DataFrame(dict(h=z.h, l=z.l, c=z.c, line=[gd(t) for t in z.index])).assign(hi=lambda x: (x.h / x.line - 1) * 100, cl=lambda x: (x.c / x.line - 1) * 100).round(1).to_string())
