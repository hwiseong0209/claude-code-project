import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib import font_manager as fm; from matplotlib.lines import Line2D; from matplotlib.patches import Patch
SP = sys.argv[1]; exec(open(f"{SP}/koru/t14.py").read().split("rows = []")[0]); X = pd.read_pickle(f"{SP}/koru/R25.pkl"); rows = []
for _, r in X.iterrows():
    i = next((i for i in (1, 2, 3) if r[f"us{i}"] > 0 and r[f"uh{i}"] > 0 and r[f"ch{i}"] >= .015), None)
    if i is None: continue
    x = r.d; k = day(x, B) if x >= B.index[0].date() else day(x, E, 3); k = day(x, yk) if k is None else k; w = k.reindex(pd.date_range(T(x, "09:00"), T(x, "09:59"), freq="1min")).ffill()[["o", "h", "l", "c"]].values; q = sh(x); s, h = [z[["o", "c"]].values for z in q]; a = (s + h) / 2; on, j = False, i
    while j < 15 or (on and j < 30):
        if a[j, 1] / a[i, 0] - 1 >= .005: on = True
        b = a[j, 1] < a[j, 0]; j += 1
        if on and b: break
    net = w[j, 0] / w[i, 0] - 1 - FEE; assert abs(net - r[f"삼닉{i}"]) < 1e-9; rows.append(dict(d=x, i=i, j=j, net=net, on=on, ch=r[f"ch{i}"], cs=r[f"cs{i}"], uh=r[f"uh{i}"], ku=w[i, 0] / w[0, 0] - 1, h3=h[i + 3, 0] / h[i, 0] - 1, s3=s[i + 3, 0] / s[i, 0] - 1, k3=w[i + 3, 0] / w[i, 0] - 1, hj=h[j, 0] / h[i, 0] - 1, sj=s[j, 0] / s[i, 0] - 1, kj=w[j, 0] / w[i, 0] - 1, kmax=w[i:j, 1].max() / w[i, 0] - 1, hmax=h[i:j, 1].max() / h[i, 0] - 1, w=w, s=s, h=h))
F = pd.DataFrame(rows); win = F.net > 0; num = ["ch", "cs", "uh", "ku", "h3", "s3", "k3", "hj", "sj", "kj", "kmax", "hmax"]; L = F[~win].sort_values("d", ascending=False); print(len(F), win.sum(), f"{F.net.mean():+.2%}"); z = L[["d", "i", "j", "on", "net"] + num].copy(); z[["net"] + num] = (z[["net"] + num] * 100).round(2); print(z.to_string(index=False)); print("중앙 이긴/진", {c: (f"{F[c][win].median():+.2%}", f"{F[c][~win].median():+.2%}") for c in num}); g_ = lambda v: f"{len(v)}번 이긴 {(v>0).sum()} {v.mean():+.2%}" if len(v) else "없음"; print("3분 뒤 닉스 산 값 위", g_(F.net[F.h3 > 0]), "| 아래", g_(F.net[F.h3 <= 0]), "| 3분 뒤 코루 위", g_(F.net[F.k3 > 0]), "| 아래", g_(F.net[F.k3 <= 0]))
Hf = lambda x: (lambda v: (v[["o", "h", "l", "c"]] / v.o.iloc[0]).values)(day(x, H)) if x <= H.index[-1].date() else None
INK, SUB, GR, UP, DN = "#191919", "#666666", "#e6e6e6", "#ec4647", "#257de0"; [fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{w}.ttf") for w in "RB"]; plt.rcParams.update({"font.family": "NanumSquareRound", "axes.unicode_minus": False}); n = len(L); f, ax = plt.subplots(n, 2, figsize=(11, 3.2 * n + 1.5), dpi=170, gridspec_kw=dict(wspace=.16, hspace=.36, left=.065, right=.985, top=1 - 2.05 / (3.2 * n + 1.5), bottom=.02)); f.patch.set_facecolor("#fff"); fh = 3.2 * n + 1.5
for row, (_, r) in zip(ax, L.iterrows()):
    i, j = r.i, r.j; hv = Hf(r.d)
    for a, v, nm in ((row[0], (hv[:31] * (1 + G.닉[r.d]) - 1) * 100, "닉스"), (row[1], (r.w[:31] / r.w[0, 0] - 1) * 100, "코루")):
        a.axvspan(i - .5, j - .5, color="#f3f3f3", lw=0, zorder=0); a.axhline(v[i, 0], color=SUB, lw=1.1, ls=(0, (5, 3)), zorder=1)
        for x, (o, hh, l, c) in enumerate(v): cl = UP if c >= o else DN; a.plot([x, x], [l, hh], color=cl, lw=1.2, zorder=3); a.bar(x, max(abs(c - o), .012), bottom=min(o, c), width=.66, color=cl, zorder=4)
        lo, hi = v[:, 2].min(), v[:, 1].max(); pad = (hi - lo) * .2; a.set_ylim(lo - pad, hi + pad); a.set_xlim(-.8, 30.8)
        a.annotate("매수", (i, v[i, 2]), (i, lo - pad * .85), ha="center", va="bottom", fontsize=11, fontweight="bold", color=INK, arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2, shrinkA=0, shrinkB=2)); a.annotate("매도", (j, v[j, 1]), (j, hi + pad * .85), ha="center", va="top", fontsize=11, fontweight="bold", color=INK, arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.2, shrinkA=0, shrinkB=2))
        a.set_title(f"{r.d.month}월 {r.d.day}일   닉스 {('+30% 안팎' if r.ch >= .295 else f'{r.ch*100:+.1f}%')}에 매수" if nm == "닉스" else f"코루 결과 {r.net*100:+.1f}%", loc="left", fontsize=13.5, fontweight="bold", color=INK, pad=8); a.set_xticks([0, 5, 10, 15, 20, 25, 30], ["9:00", "9:05", "9:10", "9:15", "9:20", "9:25", "9:30"]); a.yaxis.set_major_locator(matplotlib.ticker.MaxNLocator(5)); a.yaxis.set_major_formatter(lambda y, _: "0%" if abs(y) < 1e-6 else f"{y:+.1f}%"); a.tick_params(length=0, labelsize=10, colors=SUB); a.grid(axis="y", color=GR, lw=.8); a.set_axisbelow(True); [q.set_visible(False) for q in a.spines.values()]
f.text(.012, 1 - .45 / fh, "닉스 기준으로 샀는데 진 날 5번", fontsize=18, fontweight="bold", color=INK); f.text(.012, 1 - .8 / fh, "닉스는 전날 종가보다 얼마나 올랐는지(토스 등락률처럼, 분봉은 선물 가격), 코루는 9시 가격보다 얼마나 움직였는지. 결과는 수수료 뺀 값", fontsize=11.5, color=SUB); f.legend(handles=[Patch(color=UP, label="양봉"), Patch(color=DN, label="음봉"), Patch(color="#ededed", label="들고 있던 시간"), Line2D([], [], color=SUB, lw=1.2, ls=(0, (5, 3)), label="산 가격")], loc="upper left", bbox_to_anchor=(.005, 1 - .92 / fh), ncol=4, frameon=False, fontsize=11.5, labelcolor=INK, handlelength=1.9); f.savefig(f"{SP}/koru/koru_hynix_loss_v2.png", facecolor="#fff")

print("닉스 5%↑", g_(F.net[F.ch >= .05]), "| 1.5~5%", g_(F.net[F.ch < .05]), "| 이길때", f"{F.net[win].mean():+.2%}", "질때", f"{F.net[~win].mean():+.2%}", "본전 승률", f"{-F.net[~win].mean() / (F.net[win].mean() - F.net[~win].mean()):.0%}")
m = F.sort_values("d").net > 0; print("순서", "".join("O" if q else "X" for q in m))

for _, r in L.iterrows(): hv = Hf(r.d); q = (hv * (1 + G.닉[r.d]) - 1) * 100; print(r.d, "9:00 닉스", round(q[0, 0], 1), "살 때", round(q[r.i, 0], 1), "팔 때", round(q[r.j, 0], 1), "9:30", round(q[30, 0], 1), "양봉?", ["양" if z[3] > z[0] else "음" for z in q[:r.i]])
