"""2번: 사용자 교정 선(저점 셋)으로 다시 긋고 뒤 결과까지 / 3번 결과"""
import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
SP = sys.argv[1]; [fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf") for f in "RB"]; plt.rcParams["font.family"] = "NanumSquareRound"; INK = "#191919"; N = 260
D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["1995-01-01":]; W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna(); P = pd.read_pickle(f"{SP}/set2/pool.pkl")
def go(q, a, aft, lines, tags, title, fn, ylim, labels):
    x = (W.iloc[q["e"]-N:q["e"]+aft] * q["s"]).reset_index(drop=True); fig, ax = plt.subplots(figsize=(12, 6.75), dpi=200); ax.axvspan(N - .5, N + aft, color="#f3f3f3", zorder=0); ax.text(N + .4, ylim[1] - (ylim[1]-ylim[0]) * .05, "결과", fontsize=12.5, color="#555555")
    for k in range(a, len(x)):
        r = x.iloc[k]; c = "#00b894" if r.c >= r.o else "#ec4647"; ax.vlines(k, r.l, r.h, color=c, lw=1.1, zorder=2); ax.add_patch(plt.Rectangle((k-.34, min(r.o, r.c)), .68, max(abs(r.c-r.o), .8), color=c, zorder=2))
    for (f, i0, c, pts) in lines:
        ax.plot([max(a, i0), N + aft - .5], [f(max(a, i0)), f(N + aft - .5)], color=c, lw=2, zorder=3)
        for p in pts: ax.plot(p, x.l[p] if c != "#b3261e" else x.h[p], "o", ms=9, mfc="white", mec=c, mew=2, zorder=5)
    for (i, y, t, dx, dy) in tags: ax.annotate(t, (i, y), xytext=(dx, dy), textcoords="offset points", fontsize=12.5, color=INK, ha="center", arrowprops=dict(arrowstyle="-", color="#777777", lw=1), zorder=6); ax.plot(i, y, "o", ms=9, mfc="white", mec=INK, mew=2, zorder=5)
    for (y, t) in labels: ax.text(N + aft + .8, y, t, fontsize=12, color=INK, va="center")
    ax.set_xlim(a - 1, N + aft + (N + aft - a) * .17); ax.set_ylim(*ylim); ax.set_xticks([]); ax.grid(axis="y", color="#e6e6e6", lw=.8); ax.set_axisbelow(True)
    for z in ("top", "right"): ax.spines[z].set_visible(False)
    for z in ("left", "bottom"): ax.spines[z].set_color("#cccccc")
    ax.tick_params(colors="#666666", labelsize=11); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")); ax.set_title(title, loc="left", fontsize=14, fontweight="bold", color=INK); fig.tight_layout(); fig.savefig(fn, facecolor="white"); plt.close(fig); return x
q = P[5]; L = q["x"].l.values; m = (L[208] - L[147]) / 61; u = lambda i: L[147] + m * (i - 147); r = [z for z in q["ls"] if z[0] == "지지"][0][1]; s_ = lambda i: r[0] + r[1] * (i - r[2])
go(q, 120, 19, [(u, 147, "#1f5fbf", (147, 184, 208)), (s_, r[2], "#6b3fa0", (r[3],))], [(N - 1, q["x"].c.iloc[-1], "여기가 그림 끝 1,846\n이미 선 위", -75, 62)], "2번: 세 저점을 이은 선과 그 뒤 (2006년 10월부터)", f"{SP}/set2/result_2.png", (1370, 2060), [(u(N+18.5), "세 저점 선"), (s_(N+18.5), "지금 지지선")])
q = P[8]; h = [z for z in q["ls"] if z[0] == "가로"][0]; r = [z for z in q["ls"] if z[0] == "지지"][0][1]; s3 = lambda i: r[0] + r[1] * (i - r[2])
go(q, 180, 25, [(lambda i: h[1][0], h[1][2], "#b3261e", (h[1][2],)), (s3, r[2], "#6b3fa0", (r[3],))], [(N - 1, q["x"].c.iloc[-1], "여기가 그림 끝 2,572", -90, 80), (N + 18, (W.l.iloc[q["e"]+18] * q["s"]), "2014년 10월\n지지선까지 깨짐", 25, -60)], "3번: 저항을 뚫고 올라간 뒤 지지선까지 밀림 (2014년 6월부터)", f"{SP}/set2/result_3.png", (1880, 2920), [(h[1][0] - 12, "가로 저항"), (s3(N+24.5) + 14, "지지선")])
