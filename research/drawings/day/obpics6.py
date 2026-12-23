import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm; from matplotlib.patches import Rectangle
SP = sys.argv[1]
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"; plt.rcParams["axes.unicode_minus"] = False
B = pd.read_pickle(f"{SP}/day/bars5.pkl"); ag = dict(o="first", h="max", l="min", c="last"); X = {("SOXL", iv): (B[("SOXL", iv)] if iv in ("5m", "60m") else B[("SOXL", "5m")].resample(iv[:-1] + "min").agg(ag).dropna()) for iv in ("5m", "10m", "15m", "30m", "60m")}; x = pd.read_pickle(f"{SP}/day/two6.pkl"); x = x[x.sweep & (x.tk == "SOXL")]; J = [a.split("|") for a in sys.argv[2].split(",")]; s = pd.concat([x[(x.iv == iv) & (x.sig == pd.Timestamp(t, tz="America/New_York"))] for iv, t in J])
EXT = {int(a.split(':')[0]): int(a.split(':')[1]) for a in sys.argv[3].split(',')} if len(sys.argv) > 3 else {}
for no, (_, r) in enumerate(s.iterrows(), 1):
    D = X[("SOXL", r.iv)]; i, m, k, sd, j, e = int(r.i), int(r.m), int(r.k), int(r.sd), (int(r.j) if r.touch else None), (int(r["e종가"]) if r.touch else None); o, c, h, l = (D[q].values for q in "ochl")
    a, b = min(k - 10, i - 16), min(max(e + 6, i + 16) if r.touch else i + EXT.get(no, 34), len(D)); V = D.iloc[a:b]; E = len(V); lo, hi = V.l.min(), V.h.max(); pad = hi - lo; fig, ax = plt.subplots(figsize=(10.5, 7), dpi=160); fig.patch.set_facecolor("white")
    f0, f1 = sorted((r.bot, r.top)); z0, z1 = sorted((r.zb, r.zt)); b0, b1 = sorted((r.et, r.zb))
    ax.add_patch(Rectangle((i - a - .5, f0), E - (i - a) + .5, f1 - f0, color="#2a9d5c", alpha=.20, lw=0)); ax.add_patch(Rectangle((k - a - .5, z0), E - (k - a) + .5, z1 - z0, color="#e39a1c", alpha=.22, lw=0)); ax.plot([0, E], [r.lev] * 2, color="#7a3fb0", lw=1.8, ls="--", zorder=2)
    for n, q in enumerate(V.itertuples()):
        co = "#d6403a" if q.c >= q.o else "#2f6fd0"; ax.plot([n, n], [q.l, q.h], color=co, lw=1.4 if E < 60 else 1, zorder=3); ax.add_patch(Rectangle((n - .36, min(q.o, q.c)), .72, max(abs(q.c - q.o), pad * .002), color=co, zorder=3))
    ax.add_patch(Rectangle((k - a - .62, min(l[k], l[m]) - pad * .006), 2.24, max(h[k], h[m]) - min(l[k], l[m]) + pad * .012, fill=False, ec="#111", lw=1.8, zorder=4))
    ax.plot([E + E * .012] * 2, [b0, b1], color="#111", lw=5, solid_capstyle="butt", zorder=5)
    L_ = [("FVG", (f0 + f1) / 2, "#1d7a45"), ("오더블럭", (z0 + z1) / 2, "#a86c08"), ("지지대" if sd > 0 else "저항대", r.lev, "#6a34a0"), (f"손절 {r.zb:.2f}", r.zb, "#111"), (("매수" if sd > 0 else "숏") + f" 시작 {r.et:.2f}", r.et, "#111")]; L_.sort(key=lambda t: t[1]); ys = [t[1] for t in L_]; g = pad * .052
    for _ in range(200):
        for z in range(len(ys) - 1):
            if ys[z+1] - ys[z] < g: q = (g - (ys[z+1] - ys[z])) / 2; ys[z] -= q; ys[z+1] += q
    for (t, _, co), y in zip(L_, ys): ax.text(E + E * .035, y, t, color=co, va="center", fontsize=14, weight="bold")
    win = r["종가"] > 0; up_ = sd > 0
    for xx, tx, base, dr in () if not r.touch else ((j - a, "진입", l[j] if up_ else h[j], -1 if up_ else 1), (e - a, "익절" if win else "손절", (h[e] if up_ else l[e]) if win else (l[e] if up_ else h[e]), (1 if up_ else -1) if win else (-1 if up_ else 1))):
        xx_ = xx
        if tx == "진입":
            def clash(dr_): yy = (h[j] if dr_ > 0 else l[j]) + dr_ * pad * .10; w_ = int(E * .045) + 1; return sum(1 for z in range(max(a, j - w_), min(b, j + w_ + 1)) if l[z] < yy + pad * .03 and h[z] > yy - pad * .03) + (dr_ == dr and e - j < 6) * 9
            dr = min((dr, -dr), key=clash); base = h[j] if dr > 0 else l[j]
        ax.annotate(tx, (xx, base + dr * pad * .01), xytext=(xx_, base + dr * pad * .10), ha="center", va="center", fontsize=14, weight="bold", arrowprops=dict(arrowstyle="->", color="#111", lw=1.4), zorder=6)
    ax.set_ylim(min(lo, *ys) - pad * .12, max(hi, *ys) + pad * .12); ax.set_xlim(-1, E * 1.24); tk = list(range(0, E, max(1, E // 5))); ax.set_xticks(tk); ax.set_xticklabels([V.index[z].strftime("%m/%d %H:%M") for z in tk], fontsize=10); ax.set_title(f"{no}번  속슬 {"1시간봉" if r.iv == "60m" else r.iv[:-1] + "분봉"}, {'롱' if up_ else '숏'}", fontsize=17, loc="left", pad=12); [ax.spines[z].set_visible(False) for z in ("top", "right")]; ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True); fig.tight_layout(); fig.savefig(f"{SP}/day/ob6_{no}.png"); plt.close(fig)
    print(no, r.iv, sd, r.sig, "진입", r.d, "나옴", D.index[e] if r.touch else None, f"닿으면 {r['닿으면']*100:+.1f} 종가 {r['종가']*100:+.1f}", "색", r.three, "추세", r.trend)
