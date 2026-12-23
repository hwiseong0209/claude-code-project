import sys, json, numpy as np, pandas as pd; SP = sys.argv[1]; s = open(f"{SP}/day/blind.py").read()
x = pd.read_pickle(f"{SP}/day/fin.pkl"); X = pd.read_pickle(f"{SP}/day/bars5.pkl"); ag = dict(o="first", h="max", l="min", c="last"); K = {k["no"]: k for k in json.load(open(f"{SP}/day/blind_key.json"))}
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm; from matplotlib.patches import Rectangle
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"; NM = dict(SOXL="속슬", SNDK="샌디스크", MU="마이크론")
for no in map(int, sys.argv[2].split(",")):
    k_ = K[no]; r = x[(x.tk == k_["tk"]) & (x.iv == k_["iv"]) & (x.sd == k_["sd"]) & (x.sig.astype(str) == k_["sig"]) & (x.j == k_["j"])].iloc[0]; D = X[(r.tk, "5m")] if r.iv == "5m" else X[(r.tk, "5m")].resample(r.iv[:-1] + "min").agg(ag).dropna()
    i, m, k, j, sd = int(r.i), int(r.m), int(r.k), int(r.j), int(r.sd); e1, e2 = int(r["e닿으면"]), int(r["e종가"]); print(no, r.tk, r.iv, "신호", r.sig, "진입", D.index[j], f"매수 {r.et:.2f} 손절 {r.zb:.2f} 목표 {k_['near']:.2f} | 닿으면 {r['닿으면']*100:+.1f} ({D.index[e1]}) | 종가 {r['종가']*100:+.1f} ({D.index[e2]}, 종가 {D.c.iloc[e2]:.2f})")
    F = D.iloc[j:j+80]; print("   진입 뒤 최저", round(F.l.min(), 2), F.l.idxmin(), "최고", round(F.h.max(), 2), F.h.idxmax()); print(D.iloc[j-1:j+8].round(2).to_string())
    a, b = k - 8, min(max(e2, j) + 26, len(D)); V = D.iloc[a:b]; E = len(V); lo, hi = V.l.min(), max(V.h.max(), k_["near"]); pad = hi - lo; fig, ax = plt.subplots(figsize=(11, 7), dpi=160); fig.patch.set_facecolor("white")
    ax.add_patch(Rectangle((i - a - .5, r.bot), E - i + a + .5, r.top - r.bot, color="#2a9d5c", alpha=.2, lw=0)); ax.add_patch(Rectangle((k - a - .5, r.zb), E - k + a + .5, r.zt - r.zb, color="#e39a1c", alpha=.26, lw=0)); ax.axvline(j - a - .5, color="#999", lw=1.2, ls=":"); ax.text(j - a - .2, hi + pad * .03, "여기부터 가렸던 부분", fontsize=12, color="#666", va="bottom")
    for n, q in enumerate(V.itertuples()): co = "#d6403a" if q.c >= q.o else "#2f6fd0"; ax.plot([n, n], [q.l, q.h], color=co, lw=1.4, zorder=3); ax.add_patch(Rectangle((n - .36, min(q.o, q.c)), .72, max(abs(q.c - q.o), pad * .002), color=co, zorder=3))
    kk, mm = D.iloc[k], D.iloc[m]; ax.add_patch(Rectangle((k - a - .7, min(kk.l, mm.l) - pad * .008), 2.4, max(kk.h, mm.h) - min(kk.l, mm.l) + pad * .016, fill=False, ec="#111", lw=1.7, zorder=4)); L_ = [(f"매수 {r.et:.2f}", r.et, "#111"), (f"손절 {r.zb:.2f}", r.zb, "#2f6fd0"), (f"직전 고점 {k_['near']:.2f}", k_["near"], "#d6403a")]
    for t, y, co in L_: ax.plot([j - a, E], [y, y], color=co, lw=1.2, ls="--", zorder=2)
    L_ += [("FVG", (r.bot + r.top) / 2, "#1d7a45"), ("오더블럭", (r.zb + r.zt) / 2, "#a86c08")]; L_.sort(key=lambda t: t[1]); ys = [t[1] for t in L_]; g = pad * .05
    for _ in range(300):
        for z in range(len(ys) - 1):
            if ys[z+1] - ys[z] < g: q = (g - (ys[z+1] - ys[z])) / 2; ys[z] -= q; ys[z+1] += q
    for (t, _, co), y in zip(L_, ys): ax.text(E + .8, y, t, color=co, va="center", fontsize=14, weight="bold")
    ax.set_xlim(-1, E * 1.22); ax.set_ylim(min(lo, *ys) - pad * .06, hi + pad * .12); s_ = max(1, E // 6); ax.set_xticks(range(0, E, s_)); ax.set_xticklabels([V.index[z].strftime("%m/%d %H:%M") for z in range(0, E, s_)], fontsize=10); ax.set_title(f"{no}번  {NM[r.tk]} {r.iv[:-1]}분봉 롱, 결과 ({r.sig:%Y년})", fontsize=17, loc="left", pad=12); [ax.spines[z].set_visible(False) for z in ("top", "right")]; ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True); fig.tight_layout(); fig.savefig(f"{SP}/day/open6_{no}.png"); plt.close(fig)
