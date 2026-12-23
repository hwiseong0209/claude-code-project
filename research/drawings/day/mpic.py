import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm; from matplotlib.patches import Rectangle
SP = sys.argv[1]
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"; plt.rcParams["axes.unicode_minus"] = False
X = pd.read_pickle(f"{SP}/day/bars5.pkl"); x = pd.read_pickle(f"{SP}/day/mtf2_60mx_1.pkl"); D1, D5 = X[("SOXL", "60mx")], X[("SOXL", "5m")]
def cd(ax, V, pad):
    for n, q in enumerate(V.itertuples()):
        co = "#d6403a" if q.c >= q.o else "#2f6fd0"; ax.plot([n, n], [q.l, q.h], color=co, lw=1.2, zorder=3); ax.add_patch(Rectangle((n - .36, min(q.o, q.c)), .72, max(abs(q.c - q.o), pad * .002), color=co, zorder=3))
def lab(ax, L_, X0, pad):
    L_.sort(key=lambda t: t[1]); ys = [t[1] for t in L_]; g = pad * .058
    for _ in range(300):
        for z in range(len(ys) - 1):
            if ys[z+1] - ys[z] < g: q = (g - (ys[z+1] - ys[z])) / 2; ys[z] -= q; ys[z+1] += q
    for (t, _, co), y in zip(L_, ys): ax.text(X0, y, t, color=co, va="center", fontsize=13, weight="bold")
    return ys
for no, (sig, res) in enumerate((a.split("|") for a in sys.argv[2].split(",")), 1):
    r = x[(x.tk == "SOXL") & (x.sig == pd.Timestamp(sig, tz="America/New_York"))].iloc[0]; sd = int(r.sd); i = int(r.zi); t0, tB = int(r.t0), int(r.tB); z0, z1 = sorted((r.zb, r.zt)); f0, f1 = sorted((r.bot, r.top)); en, st, tp = D5.o.iloc[tB + 1], r.swB, r.tp
    e = next(j for j in range(tB + 1, len(D5)) if sd * ((D5.l.iloc[j] if sd > 0 else D5.h.iloc[j]) - st) <= 0 or (j > tB + 1 and sd * ((D5.h.iloc[j] if sd > 0 else D5.l.iloc[j]) - tp) >= 0)); win = r.B5 > 0
    k = next(k for k in range(i, i - 201, -1) if abs(D1.l.iloc[k] - z0) < 1e-3 * z0 and abs(D1.h.iloc[k] - z1) < 1e-3 * z1); h0 = D1.index.searchsorted(D5.index[t0], side="right") - 1
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 6.8), dpi=150); fig.patch.set_facecolor("white")
    a, b = min(k - 12, i - 18), min(h0 + 2, len(D1)); V = D1.iloc[a:b]; E = len(V); pad = V.h.max() - V.l.min(); cd(a1, V, pad)
    a1.add_patch(Rectangle((i - a - .5, f0), E - i + a + .5, f1 - f0, color="#2a9d5c", alpha=.2, lw=0)); a1.add_patch(Rectangle((k - a - .5, z0), E - k + a + .5, z1 - z0, color="#e39a1c", alpha=.28, lw=0)); a1.add_patch(Rectangle((k - a - .6, z0 - pad * .004), 1.2, z1 - z0 + pad * .008, fill=False, ec="#111", lw=1.6, zorder=4))
    L_ = [("FVG", (f0 + f1) / 2, "#1d7a45"), ("오더블럭", (z0 + z1) / 2, "#a86c08")]
    if r.cnt >= 3: a1.plot([0, E], [r.lev] * 2, color="#7a3fb0", lw=1.6, ls="--", zorder=2); L_.append(("지지대" if sd > 0 else "저항대", r.lev, "#6a34a0"))
    ys = lab(a1, L_, E + E * .02, pad); a1.add_patch(Rectangle((h0 - a - 1.4, V.l.iloc[max(0, h0-a-1):].min() - pad * .02), 2.8, V.h.iloc[max(0, h0-a-1):].max() - V.l.iloc[max(0, h0-a-1):].min() + pad * .04, fill=False, ec="#111", lw=1.4, ls=":", zorder=5)); a1.set_xlim(-1, E * 1.2); a1.set_ylim(min(V.l.min(), *ys) - pad * .06, max(V.h.max(), *ys) + pad * .06); a1.set_title("① 1시간봉에서 자리 확인", fontsize=16, loc="left", pad=10); s_ = max(1, E // 4); a1.set_xticks(range(0, E, s_)); a1.set_xticklabels([V.index[z].strftime("%m/%d %H:%M") for z in range(0, E, s_)])
    a, b = t0 - 14, min(max(e + 8, tB + 20), len(D5)); V = D5.iloc[a:b]; E = len(V); pad = max(V.h.max(), tp) - V.l.min(); cd(a2, V, pad); a2.add_patch(Rectangle((-1, z0), E + 1, z1 - z0, color="#e39a1c", alpha=.28, lw=0)); a2.add_patch(Rectangle((tB - 1 - a - .55, min(V.l.iloc[tB-1-a:tB-a+1]) - pad * .008), 2.1, V.h.iloc[tB-1-a:tB-a+1].max() - V.l.iloc[tB-1-a:tB-a+1].min() + pad * .016, fill=False, ec="#111", lw=1.6, zorder=4))
    for v, co in ((en, "#111"), (st, "#2f6fd0"), (tp, "#d6403a")): a2.plot([tB + 1 - a, E], [v, v], color=co, lw=1.2, ls="--", zorder=2)
    ys = lab(a2, [(f"{'매수' if sd > 0 else '숏'} {en:.2f}", en, "#111"), (f"손절 {st:.2f}", st, "#2f6fd0"), (f"익절 {tp:.2f}", tp, "#d6403a"), ("오더블럭", (z0 + z1) / 2, "#a86c08")], E + E * .02, pad); a2.annotate("익절" if win else "손절", (e - a, (D5.h if win == (sd > 0) else D5.l).iloc[e]), xytext=(e - a, (D5.h if win == (sd > 0) else D5.l).iloc[max(a, e-3):min(b, e+6)].agg("max" if win == (sd > 0) else "min") + (1 if win == (sd > 0) else -1) * pad * .09), ha="center", va="center", fontsize=13, weight="bold", arrowprops=dict(arrowstyle="->", lw=1.3), zorder=6)
    a2.set_xlim(-1, E * 1.24); a2.set_ylim(min(V.l.min(), *ys) - pad * .15, max(V.h.max(), tp, *ys) + pad * .15); a2.set_title("② 5분봉에서 장악형 나오면 진입", fontsize=16, loc="left", pad=10); s_ = max(1, E // 4); a2.set_xticks(range(0, E, s_)); a2.set_xticklabels([V.index[z].strftime("%m/%d %H:%M") for z in range(0, E, s_)])
    for ax in (a1, a2): [ax.spines[z].set_visible(False) for z in ("top", "right")]; ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True)
    fig.suptitle(f"{no}번  속슬 {'롱' if sd > 0 else '숏'}, {res}", fontsize=19, x=.02, ha="left"); fig.tight_layout(rect=(0, 0, 1, .97)); fig.savefig(f"{SP}/day/mtf_{no}.png"); plt.close(fig); print(no, r.B5, D5.index[tB + 1], "->", D5.index[e], en, st, tp)
