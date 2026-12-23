"""결과 가린 자리 문제: 매수 구간에 닿기 직전 캔들까지만. 뽑기는 무작위(결과 안 봄), 날짜는 시각만"""
import sys, json, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm; from matplotlib.patches import Rectangle
SP = sys.argv[1]; NM = dict(SOXL="속슬", MU="마이크론", SNDK="샌디스크", TQQQ="TQQQ", QQQ="QQQ", NVDA="엔비디아")
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"; plt.rcParams["axes.unicode_minus"] = False
x = pd.read_pickle(f"{SP}/day/fin.pkl"); X = pd.read_pickle(f"{SP}/day/bars5.pkl"); ag = dict(o="first", h="max", l="min", c="last"); x = x[x.touch & (x.cnt >= 3) & x.trend & x.strict & (x.j - x.i >= 4) & (x["size"] >= .2) & (x.i - x.k <= 40)]
shown = {("SOXL", "2025-09-24"), ("SOXL", "2025-12-10"), ("SOXL", "2025-08-11"), ("SOXL", "2026-07-14")}; x = x[[(t, str(s.date())) not in shown for t, s in zip(x.tk, x.sig)]].drop_duplicates(["tk", "sd", "day"]); rng = np.random.default_rng(1222); a = x[x.tk == "SOXL"]; b = x[x.tk != "SOXL"]; pick = pd.concat([a.sample(min(3, len(a)), random_state=1222), b.sample(5 - min(3, len(a)), random_state=1222)]); pick = pick.sample(frac=1, random_state=7); print(len(a), len(b), len(pick)); key = []
for no, (_, r) in enumerate(pick.iterrows(), 1):
    D = X[(r.tk, "5m")] if r.iv == "5m" else X[(r.tk, "5m")].resample("60min" if r.iv == "60mx" else r.iv[:-1] + "min").agg(ag).dropna(); i, m, k, sd, j = int(r.i), int(r.m), int(r.k), int(r.sd), int(r.j); assert D.index[i] == r.sig
    a, b = min(k - 40, j - 75), j; V = D.iloc[a:b]; E = len(V); lo, hi = V.l.min(), V.h.max(); pad = hi - lo; fig, ax = plt.subplots(figsize=(11, 7), dpi=160); fig.patch.set_facecolor("white"); f0, f1 = sorted((r.bot, r.top)); z0, z1 = sorted((r.zb, r.zt)); b0, b1 = sorted((r.et, r.zb))
    ax.add_patch(Rectangle((i - a - .5, f0), E - i + a + 6, f1 - f0, color="#2a9d5c", alpha=.20, lw=0)); ax.add_patch(Rectangle((k - a - .5, z0), E - k + a + 6, z1 - z0, color="#e39a1c", alpha=.26, lw=0)); ax.plot([0, E + 5], [r.lev] * 2, color="#7a3fb0", lw=1.8, ls="--", zorder=2)
    for n, q in enumerate(V.itertuples()): co = "#d6403a" if q.c >= q.o else "#2f6fd0"; ax.plot([n, n], [q.l, q.h], color=co, lw=1.2, zorder=3); ax.add_patch(Rectangle((n - .36, min(q.o, q.c)), .72, max(abs(q.c - q.o), pad * .002), color=co, zorder=3))
    kk, mm = D.iloc[k], D.iloc[m]; ax.add_patch(Rectangle((k - a - .7, min(kk.l, mm.l) - pad * .008), 2.4, max(kk.h, mm.h) - min(kk.l, mm.l) + pad * .016, fill=False, ec="#111", lw=1.7, zorder=4)); ax.plot([E + 6.6] * 2, [b0, b1], color="#111", lw=5, solid_capstyle="butt", zorder=5)
    near = D.h.iloc[i:j].max() if sd > 0 else D.l.iloc[i:j].min(); L_ = [("FVG", (f0 + f1) / 2, "#1d7a45"), ("오더블럭", (z0 + z1) / 2, "#a86c08"), ("지지대" if sd > 0 else "저항대", r.lev, "#6a34a0"), (f"손절 {r.zb:.2f}", r.zb, "#111"), (("매수" if sd > 0 else "숏") + f" 시작 {r.et:.2f}", r.et, "#111"), (("직전 고점 " if sd > 0 else "직전 저점 ") + f"{near:.2f}", near, "#d6403a" if sd > 0 else "#2f6fd0")]; L_.sort(key=lambda t: t[1]); ys = [t[1] for t in L_]; g = pad * .05
    for _ in range(300):
        for z in range(len(ys) - 1):
            if ys[z+1] - ys[z] < g: q = (g - (ys[z+1] - ys[z])) / 2; ys[z] -= q; ys[z+1] += q
    for (t, _, co), y in zip(L_, ys): ax.text(E + 8, y, t, color=co, va="center", fontsize=14, weight="bold")
    iv = "1시간" if r.iv == "60mx" else r.iv[:-1] + "분"; ax.set_ylim(min(lo, *ys) - pad * .06, max(hi, *ys) + pad * .06); ax.set_xlim(-1, (E + 8) * 1.22); s_ = max(1, E // 6); ax.set_xticks(range(0, E, s_)); ax.set_xticklabels([V.index[z].strftime("%H:%M") for z in range(0, E, s_)], fontsize=10); ax.set_title(f"{no}번  {NM[r.tk]} {iv}봉, {'롱' if sd > 0 else '숏'} 자리", fontsize=17, loc="left", pad=12); [ax.spines[z].set_visible(False) for z in ("top", "right")]; ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True); fig.tight_layout(); fig.savefig(f"{SP}/day/blind_{no}.png"); plt.close(fig)
    key.append(dict(no=no, tk=r.tk, iv=r.iv, sd=sd, sig=str(r.sig), j=j, et=r.et, zb=r.zb, near=near))
json.dump(key, open(f"{SP}/day/blind_key.json", "w"))
