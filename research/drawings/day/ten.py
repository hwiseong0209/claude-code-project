import sys, json, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm; from matplotlib.patches import Rectangle; from PIL import Image; SP = sys.argv[1]
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"; LIM = {"5m": 100, "10m": 80, "15m": 60, "30m": 45, "60mx": 35}; NM = {"5m": "5분봉", "10m": "10분봉", "15m": "15분봉", "30m": "30분봉", "60mx": "1시간봉"}
x = pd.read_pickle(f"{SP}/day/les.pkl"); Y = pd.read_pickle(f"{SP}/day/stp2.pkl"); Y = Y[Y.tk == "SOXL"].sort_values("d"); X = pd.read_pickle(f"{SP}/day/bars5.pkl"); ag = dict(o="first", h="max", l="min", c="last"); ims = []
for no, (ix, q) in enumerate(Y.iterrows(), 1):
    r = x.loc[ix]; D = X[("SOXL", r.iv)] if r.iv in ("5m", "60mx") else X[("SOXL", "5m")].resample(r.iv[:-1] + "min").agg(ag).dropna(); i, m, k, j, sd = int(r.i), int(r.m), int(r.k), int(r.j), int(r.sd); st, tp, lim = r.zb - sd * .5 * q.atr, q.tpF, LIM[r.iv]; ex, why = None, "시간 끝"
    for z in range(j, min(len(D), j + lim)):
        if sd * ((D.l.iloc[z] if sd > 0 else D.h.iloc[z]) - st) <= 0: ex, why = z, "손절"; break
        if z > j and sd * ((D.h.iloc[z] if sd > 0 else D.l.iloc[z]) - tp) >= 0: ex, why = z, "익절"; break
    if ex is None: ex = min(len(D), j + lim) - 1
    R = q["F봉절반아래"] * 100; T0 = q["F닿으면"] * 100; print(no, r.iv, "롱" if sd > 0 else "숏", D.index[i+1].strftime("%y-%m-%d %H:%M"), "매수", D.index[j].strftime("%m-%d %H:%M"), round(q.px, 2), "손절", round(st, 2), "익절", round(tp, 2), why, D.index[ex].strftime("%m-%d %H:%M"), f"{R:+.2f} 원래손절 {T0:+.2f}", "갭" if (sd * (D.o.iloc[ex] - (st if why == "손절" else tp)) * (1 if why == "익절" else -1)) > 0 else "", f"시간 {(D.index[ex]-D.index[j]).total_seconds()/3600:.1f}h")
    a, b = max(0, k - 8), min(len(D), ex + 9); V = D.iloc[a:b]; E = len(V); lo, hi = min(V.l.min(), st, tp), max(V.h.max(), tp, st); pad = hi - lo; fig, ax = plt.subplots(figsize=(11, 7), dpi=150); fig.patch.set_facecolor("white"); za, zb_ = min(r.top, r.bot), max(r.top, r.bot); oa, ob = min(r.zb, r.zt), max(r.zb, r.zt)
    ax.add_patch(Rectangle((i - a - .5, za), E - i + a + .5, zb_ - za, color="#2a9d5c", alpha=.2, lw=0)); ax.add_patch(Rectangle((k - a - .5, oa), E - k + a + .5, ob - oa, color="#e39a1c", alpha=.26, lw=0))
    for n, z in enumerate(V.itertuples()): co = "#d6403a" if z.c >= z.o else "#2f6fd0"; ax.plot([n, n], [z.l, z.h], color=co, lw=1.4, zorder=3); ax.add_patch(Rectangle((n - .36, min(z.o, z.c)), .72, max(abs(z.c - z.o), pad * .002), color=co, zorder=3))
    kk, mm = D.iloc[k], D.iloc[m]; ax.add_patch(Rectangle((k - a - .7, min(kk.l, mm.l) - pad * .008), 2.4, max(kk.h, mm.h) - min(kk.l, mm.l) + pad * .016, fill=False, ec="#111", lw=1.7, zorder=4)); en = "매수" if sd > 0 else "숏"
    L_ = [(f"{en} {q.px:.2f}", q.px, "#111"), (f"손절 {st:.2f}", st, "#2f6fd0"), (f"익절 {tp:.2f}", tp, "#d6403a")]
    for t, v, co in L_: ax.plot([j - a, E], [v, v], color=co, lw=1.4, ls="--", zorder=2)
    ax.plot(j - a, q.px, "o", ms=10, mfc="white", mec="#111", mew=2.2, zorder=6); ax.plot(ex - a, st if why == "손절" else tp if why == "익절" else D.c.iloc[ex], "X", ms=13, color="#2f6fd0" if R < 0 else "#d6403a", mec="white", mew=1.4, zorder=6)
    L_ += [("FVG", (za + zb_) / 2, "#1d7a45"), ("오더블럭", (oa + ob) / 2, "#a86c08")]; L_.sort(key=lambda t: t[1]); ys = [t[1] for t in L_]; g = pad * .055
    for _ in range(400):
        for z in range(len(ys) - 1):
            if ys[z+1] - ys[z] < g: h = (g - (ys[z+1] - ys[z])) / 2; ys[z] -= h; ys[z+1] += h
    for (t, _, co), v in zip(L_, ys): ax.text(E * 1.01 + .3, v, t, color=co, va="center", fontsize=14, weight="bold")
    ax.set_xlim(-1, E * 1.2); ax.set_ylim(min(lo, *ys) - pad * .06, max(hi, *ys) + pad * .06); s_ = max(1, E // 6); ax.set_xticks(range(0, E, s_)); ax.set_xticklabels([V.index[z].strftime("%m/%d %H:%M") for z in range(0, E, s_)], fontsize=10)
    ax.set_title(f"{no}번  속슬 {NM[r.iv]} {'롱' if sd > 0 else '숏'}, {why} {R:+.1f}%" + f"  ({D.index[j]:%Y년})", fontsize=18, loc="left", pad=12); [ax.spines[z].set_visible(False) for z in ("top", "right")]; ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True); fig.tight_layout(); p = f"{SP}/day/ten_{no}.png"; fig.savefig(p); plt.close(fig); ims.append(Image.open(p).convert("RGB").resize((880, 560)))
for s in range(2):
    M = Image.new("RGB", (1760, 1680), "white"); [M.paste(im, ((n % 2) * 880, (n // 2) * 560)) for n, im in enumerate(ims[s*6:s*6+6])]; M.save(f"{SP}/day/ten_sheet{s+1}.png")
