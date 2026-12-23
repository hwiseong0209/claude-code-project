import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm; from matplotlib.patches import Rectangle
SP = sys.argv[1]
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"; plt.rcParams["axes.unicode_minus"] = False
X = pd.read_pickle(f"{SP}/day/bars2.pkl"); x = pd.read_pickle(f"{SP}/day/eng.pkl"); s = x[(x.tk == "SOXL") & x.eA & x.three & x.trend]
J = [a.split("|") for a in sys.argv[2].split(",")]
for no, (iv, t) in enumerate(J, 1):
    r = s[(s.iv == iv) & (s.sig == pd.Timestamp(t, tz="America/New_York"))].iloc[0]; D = X[("SOXL", iv)]; i, m, sd = int(r.i), int(r.m), int(r.sd); k = m - 1; o, c, h, l = (D[q].values for q in "ochl"); j = int(r.j)
    a, b = i - 16, min(max(j + 10, i + 16), len(D)); V = D.iloc[a:b]; E = len(V); lo, hi = V.l.min(), V.h.max(); pad = hi - lo; fig, ax = plt.subplots(figsize=(10, 7), dpi=160); fig.patch.set_facecolor("white")
    f0, f1 = sorted((r.bot, r.top)); z0, z1 = sorted((r.zb, r.zt)); ax.add_patch(Rectangle((i - a - .5, f0), E - (i - a) + .5, f1 - f0, color="#2a9d5c", alpha=.18, lw=0)); ax.add_patch(Rectangle((k - a - .5, z0), E - (k - a) + .5, z1 - z0, color="#e39a1c", alpha=.24, lw=0))
    for n, q in enumerate(V.itertuples()):
        co = "#d6403a" if q.c >= q.o else "#2f6fd0"; ax.plot([n, n], [q.l, q.h], color=co, lw=1.6, zorder=3); ax.add_patch(Rectangle((n - .36, min(q.o, q.c)), .72, max(abs(q.c - q.o), pad * .002), color=co, zorder=3))
    b0, b1 = l[k], h[k]; ax.add_patch(Rectangle((k - a - .55, b0 - pad * .004), 1.1, b1 - b0 + pad * .008, fill=False, ec="#111", lw=1.8, zorder=4))
    ym, yo = (f0 + f1) / 2, (z0 + z1) / 2
    if abs(ym - yo) < pad * .06: yo = ym - sd * pad * .06
    ax.text(E + .2, ym, "FVG", color="#1d7a45", va="center", fontsize=15, weight="bold"); ax.text(E + .2, yo, "오더블럭", color="#a86c08", va="center", fontsize=15, weight="bold")
    ax.annotate("덮인 음봉" if sd > 0 else "덮인 양봉", (k - a, b0 - pad * .012 if sd > 0 else b1 + pad * .012), xytext=(k - a, lo - pad * .1 if sd > 0 else hi + pad * .1), ha="center", va="center", fontsize=14, arrowprops=dict(arrowstyle="->", color="#111", lw=1.3), zorder=5)
    ax.set_ylim(lo - pad * (.16 if sd > 0 else .04), hi + pad * (.04 if sd > 0 else .16)); ax.set_xlim(-1, E * 1.15); tk = list(range(0, E, max(1, E // 5))); ax.set_xticks(tk); ax.set_xticklabels([V.index[z].strftime("%m/%d %H:%M") for z in tk], fontsize=10); nm = "1시간봉" if iv == "60m" else iv[:-1] + "분봉"; ax.set_title(f"{no}번  속슬 {nm}, {'롱' if sd > 0 else '숏'}", fontsize=17, loc="left", pad=12); [ax.spines[z].set_visible(False) for z in ("top", "right")]; ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True); fig.tight_layout(); fig.savefig(f"{SP}/day/eng_{no}.png"); plt.close(fig); print(no, iv, t, f"{r['한번고점']*100:+.1f}", "음양 몸통", round(o[k], 2), round(c[k], 2), "->", round(o[m], 2), round(c[m], 2), D.index[m])
