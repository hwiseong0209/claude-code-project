import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm; from matplotlib.patches import Rectangle; from PIL import Image; SP = sys.argv[1]
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"; BG, UP, DN, TX, GR = "#17171c", "#f04452", "#3182f6", "#c9ccd3", "#2a2a31"; LIM = {"5m": 100, "10m": 80, "15m": 60, "30m": 45}
y = pd.read_pickle(f"{SP}/day/h24.pkl"); X = pd.read_pickle(f"{SP}/day/h24X.pkl"); y = y[(y.tk == "SOXX") & ~y.real & (y["size"] <= 1)].sort_values("d"); K = []
for r in y.itertuples():   # 같은 자리를 봉만 다르게 본 것은 하나만(15분 > 10분 > 5분 > 30분)
    q = next((z for z in K if z[0].sd == r.sd and abs(z[0].sig - r.sig) <= pd.Timedelta("40min") and abs(z[0].d - r.d) <= pd.Timedelta("60min")), None); w = {"15m": 0, "10m": 1, "5m": 2, "30m": 3}[r.iv]
    if q is None: K.append([r, w])
    elif w < q[1]: q[0], q[1] = r, w
ims = []; tot = []
for no, (r, _) in enumerate(K, 1):
    D = X[("SOXX", r.iv)]; mi = int(r.iv[:-1]); T = (D.index + pd.Timedelta(minutes=mi)).tz_convert("Asia/Seoul"); i, k, m, j, sd = int(r.i), int(r.k), int(r.m), int(r.j), int(r.sd); st, tp = r.z1, r.tp; ex, why = None, "시간 끝"
    for z in range(j, min(len(D), j + LIM[r.iv])):
        if sd * ((D.l.iloc[z] if sd > 0 else D.h.iloc[z]) - st) <= 0: ex, why = z, "손절"; break
        if z > j and sd * ((D.h.iloc[z] if sd > 0 else D.l.iloc[z]) - tp) >= 0: ex, why = z, "익절"; break
    if ex is None: ex = min(len(D), j + LIM[r.iv]) - 1; why = "아직 진행" if ex == len(D) - 1 else why
    g = getattr(r, "깊닿") if hasattr(r, "깊닿") else y.loc[r.Index, "깊닿"]; R = g * 300 + .4; tot.append(R); print(no, r.iv, "롱" if sd > 0 else "숏", "FVG", T[i].strftime("%m/%d %H:%M"), "진입", T[j].strftime("%m/%d %H:%M"), round(r.px, 2), "손절", round(st, 2), "익절", round(tp, 2), why, T[ex].strftime("%m/%d %H:%M"), f"속슬 {R:+.1f}", "간격", r.gapb, "추세", r.trend, "지지", r.cnt)
    a, b = max(0, k - 14), min(len(D), ex + 12); V = D.iloc[a:b]; E = len(V); lo, hi = min(V.l.min(), st, tp), max(V.h.max(), st, tp); pad = hi - lo; fig, ax = plt.subplots(figsize=(11, 7.6), dpi=160); fig.patch.set_facecolor(BG); ax.set_facecolor(BG); za, zb = min(r.top, r.bot), max(r.top, r.bot); oa, ob = min(r.zb, r.zt), max(r.zb, r.zt)
    ax.add_patch(Rectangle((i - a - .5, za), E - i + a + .5, zb - za, color="#2fbf71", alpha=.22, lw=0)); ax.add_patch(Rectangle((k - a - .5, oa), E - k + a + .5, ob - oa, color="#f0a020", alpha=.28, lw=0))
    for n, z in enumerate(V.itertuples()): co = UP if z.c >= z.o else DN; ax.plot([n, n], [z.l, z.h], color=co, lw=1.5, zorder=3); ax.add_patch(Rectangle((n - .38, min(z.o, z.c)), .76, max(abs(z.c - z.o), pad * .002), color=co, zorder=3))
    kk, mm = D.iloc[k], D.iloc[m]; ax.add_patch(Rectangle((k - a - .7, min(kk.l, mm.l) - pad * .01), 2.4, max(kk.h, mm.h) - min(kk.l, mm.l) + pad * .02, fill=False, ec="#ffffff", lw=1.6, zorder=4)); en = "매수" if sd > 0 else "숏"
    L_ = [(f"{en} {r.px:.2f}", r.px, "#ffffff"), (f"손절 {st:.2f}", st, "#6aa8ff"), (f"익절 {tp:.2f}", tp, "#ff7b86")]
    for t, v, co in L_: ax.plot([j - a, E], [v, v], color=co, lw=1.4, ls="--", zorder=2)
    ax.plot(j - a, r.px, "o", ms=10, mfc=BG, mec="#ffffff", mew=2.2, zorder=6); ax.plot(ex - a, st if why == "손절" else tp if why == "익절" else D.c.iloc[ex], "X", ms=13, color="#ffffff", mec=BG, mew=1.4, zorder=6)
    L_ += [("FVG", (za + zb) / 2, "#4fd98f"), ("오더블럭", (oa + ob) / 2, "#f5b44a")]; L_.sort(key=lambda t: t[1]); ys = [t[1] for t in L_]; h = pad * .05
    for _ in range(400):
        for z in range(len(ys) - 1):
            if ys[z+1] - ys[z] < h: q = (h - (ys[z+1] - ys[z])) / 2; ys[z] -= q; ys[z+1] += q
    for (t, _, co), v in zip(L_, ys): ax.text(E * 1.01 + .3, v, t, color=co, va="center", fontsize=14, weight="bold")
    s = max(1, E // 6); ax.set_xlim(-1, E * 1.2); ax.set_ylim(min(lo, *ys) - pad * .06, max(hi, *ys) + pad * .06); ax.set_xticks(range(0, E, s)); ax.set_xticklabels([T[a + z].strftime("%m/%d %H:%M") for z in range(0, E, s)], fontsize=11, color=TX); ax.tick_params(colors=TX, length=0); [ax.spines[z].set_visible(False) for z in ax.spines]; ax.grid(color=GR, lw=.8); ax.set_axisbelow(True)
    ax.set_title(f"{no}번  속스 {mi}분봉 {'롱' if sd > 0 else '숏'}, 속슬로 {why} {R:+.1f}%", fontsize=18, loc="left", pad=12, color="#ffffff"); fig.tight_layout(); p = f"{SP}/day/toss_{no}.png"; fig.savefig(p, facecolor=BG); plt.close(fig); ims.append(Image.open(p).convert("RGB").resize((880, 608)))
M = Image.new("RGB", (1760, 608 * ((len(ims) + 1) // 2)), BG); [M.paste(im, ((n % 2) * 880, (n // 2) * 608)) for n, im in enumerate(ims)]; M.save(f"{SP}/day/toss_sheet.png"); print("승", sum(t > 0 for t in tot), "/", len(tot), "평균", round(np.mean(tot), 2))
