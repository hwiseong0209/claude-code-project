import sys, json, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm; from matplotlib.patches import Rectangle; from PIL import Image; SP = sys.argv[1]; G_ = sys.argv[2]; TK = "SOXX,NVDA,AMD,AVGO,QQQ,MU,SNDK,SMH,TSM,INTC,MRVL,LRCX,AMAT,KLAC,ARM,QCOM,ASML,TSLA,XLK"
sys.argv = ["", SP, TK, G_]; sys.path.insert(0, f"{SP}/day"); import ov4sum as Q
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"; BG, UP, DN, TX, GR = "#17171c", "#f04452", "#3182f6", "#c9ccd3", "#2a2a31"
y = Q.y; y = y[(y["size"] <= 1.5) & (y.full >= .95) & y.trend & (y.tk != "SOXX")]; print("뽑을 자리", len(y)); y = y.sort_values(["tk", "d"]).sample(frac=1, random_state=20261222); G = sys.argv[3]; import glob; X = {}; pick = []; used = {(q["tk"], q["d"][:10]) for f_ in glob.glob(f"{SP}/day/blind/g*_key.json") if f"/{G}_key" not in f_ for q in json.load(open(f_))}
def cd(ax, V):
    pad = V.h.max() - V.l.min()
    for n, z in enumerate(V.itertuples()): co = UP if z.c >= z.o else DN; ax.plot([n, n], [z.l, z.h], color=co, lw=1.3, zorder=3); ax.add_patch(Rectangle((n - .38, min(z.o, z.c)), .76, max(abs(z.c - z.o), pad * .002), color=co, zorder=3))
for r in y.itertuples():
    if len(pick) == 10: break
    if (r.tk, str(r.d.date())) in used: continue
    X.setdefault(r.tk, pd.read_pickle(f"{SP}/day/ov4X_{r.tk}.pkl")); D = X[r.tk][r.iv]; j, k = int(r.j), int(r.k); a = max(0, min(k - 45, j - 70)); V = D.iloc[a:j]; mi = 60 if r.iv == "60mx" else int(r.iv[:-1])
    ix = V.index; same = np.array([ix[q].date() == ix[q-1].date() for q in range(1, len(ix))]); dt = np.diff(ix.values).astype("timedelta64[m]").astype(int); hole = float((same & (dt > mi)).mean())
    if hole > .03 or j - k > 120: continue
    used.add((r.tk, str(r.d.date()))); pick.append((r, D, a, mi))
ims, key = [], []
for no, (r, D, a, mi) in enumerate(pick, 1):
    j, k, i, m, sd = int(r.j), int(r.k), int(r.i), int(r.m), int(r.sd); g = 100 / D.o.iloc[a]; V = D.iloc[a:j][list("ohlc")] * g; E = len(V); px, st, tp = r.px * g, r.z1 * g, r.tp * g; px = (r.et if hasattr(r, "et") else r.px) * g
    d5 = X[r.tk]["5m"]; h = d5.index.hour * 60 + d5.index.minute; dd = d5[(h >= 570) & (h < 960)]; dd = dd[dd.index.normalize() < D.index[j].normalize()].resample("1D").agg(dict(o="first", h="max", l="min", c="last")).dropna().iloc[-70:] * g
    fig, (ax, bx) = plt.subplots(2, 1, figsize=(11, 11.5), dpi=150, gridspec_kw=dict(height_ratios=[2.3, 1])); fig.patch.set_facecolor(BG); [z.set_facecolor(BG) for z in (ax, bx)]; za, zb = sorted((r.top * g, r.bot * g)); oa, ob = sorted((r.zb * g, D.h.iloc[k] * g if sd > 0 else D.l.iloc[k] * g)); lo, hi = min(V.l.min(), st, tp), max(V.h.max(), st, tp); pad = hi - lo
    ax.add_patch(Rectangle((i - a - .5, za), E - i + a + 3, zb - za, color="#2fbf71", alpha=.24, lw=0)); ax.add_patch(Rectangle((k - a - .5, oa), E - k + a + 3, ob - oa, color="#f0a020", alpha=.28, lw=0)); cd(ax, V)
    L_ = [(("매수" if sd > 0 else "숏"), px, "#ffffff"), ("손절", st, "#6aa8ff"), ("익절", tp, "#ff7b86")]; [ax.plot([E - 6, E + 3], [v, v], color=co, lw=1.7, ls="--", zorder=4) for _, v, co in L_]; L_.sort(key=lambda t: t[1]); ys = [t[1] for t in L_]
    for _ in range(300):
        for z in range(2):
            if ys[z+1] - ys[z] < pad * .045: q = (pad * .045 - ys[z+1] + ys[z]) / 2; ys[z] -= q; ys[z+1] += q
    for (t, v0, co), v in zip(L_, ys): ax.text(E + 3.6, v, f"{t} {(v0/px-1)*100:+.2f}%" if t in ("손절", "익절") else t, color=co, va="center", fontsize=14.5, weight="bold")
    T = (D.index + pd.Timedelta(minutes=mi)).tz_convert("Asia/Seoul"); s = max(1, E // 6); ax.set_xlim(-1, E * 1.23); ax.set_ylim(lo - pad * .05, hi + pad * .05); ax.set_xticks(range(0, E, s)); ax.set_xticklabels([T[a + z].strftime("%H:%M") for z in range(0, E, s)], fontsize=11, color=TX); ax.set_title(f"{G[1:]}회차 {no}번   {'1시간' if mi == 60 else str(mi) + '분'}봉 {'롱' if sd > 0 else '숏'} 자리", fontsize=19, loc="left", pad=12, color="#fff")
    cd(bx, dd); bx.axhline(px, color="#fff", lw=1.2, ls="--", zorder=2); bx.set_title("일봉 (어제까지, 흰 점선 = 이 자리 가격)", fontsize=14, loc="left", color=TX); bx.set_xticks([]); bx.set_xlim(-1, len(dd) * 1.02)
    for z in (ax, bx): z.tick_params(colors=TX, length=0); z.set_yticklabels([]); [z.spines[q].set_visible(False) for q in z.spines]; z.grid(color=GR, lw=.8); z.set_axisbelow(True)
    fig.tight_layout(); p = f"{SP}/day/blind/{G}_{no}.png"; fig.savefig(p, facecolor=BG); plt.close(fig); ims.append(Image.open(p).convert("RGB").resize((660, 690))); key.append(dict(no=no, tk=r.tk, iv=r.iv, sd=sd, j=j, d=str(r.d), px=float(r.px), st=float(r.z1), tp=float(r.tp), R=float(getattr(r, "R")), size=float(y.loc[r.Index, "size"])))
json.dump(key, open(f"{SP}/day/blind/{G}_key.json", "w")); M = Image.new("RGB", (3300, 1380), BG); [M.paste(im, ((n % 5) * 660, (n // 5) * 690)) for n, im in enumerate(ims)]; M.save(f"{SP}/day/blind/{G}_sheet.png"); print("그림", len(ims), "정답은 파일에만")
