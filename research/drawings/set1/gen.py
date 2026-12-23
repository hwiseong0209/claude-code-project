import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
SP = sys.argv[1]; D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["1995-01-01":]; N = 170; AFT = 65
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"; INK = "#191919"; COL = dict(가로="#b3261e", 하락="#8a6100", 깨진="#1f5fbf", 지지="#6b3fa0", 밖="#b3261e")
def find(x, outhigh):
    H, L, C = x.h.values, x.l.values, x.c.values; n = len(x); c = C[-1]; out = []
    lows = [i for i in range(4, n - 4) if L[i] == L[i-4:i+5].min()]; highs = [i for i in range(4, n - 4) if H[i] == H[i-4:i+5].max()]
    big = [i for i in range(3, n - 8) if L[i] == L[max(0, i-8):i+9].min() and L[i] <= H[:i+1].max() * .95]
    ln = lambda v, a, b: (v[a], (v[b] - v[a]) / (b - a), a, b); at = lambda r, i: r[0] + r[1] * (i - r[2])
    best = None                                                                   # 지금 지지선
    for a in big:
        if L[a+1:].min() < L[a]: continue
        ps = [p for p in lows if p - a >= 10 and L[p] > L[a] and L[p+1:].min() >= L[p]]
        if not ps: continue
        p = min(ps, key=lambda p: (L[p] - L[a]) / (p - a)); r = ln(L, a, p); k = np.arange(p + 1, n)
        if len(k) and (C[k] < at(r, k) * .985).any(): continue
        if best is None or at(r, n-1) > at(best, n-1): best = r
    if best and at(best, n-1) <= c * 1.01: out.append(("지지", best))
    cand = []                                                                     # 깨진 지지선
    for a in big:
        for t in range(a + 20, n):
            ps = [p for p in lows if p - a >= 10 and p + 4 <= t - 1 and L[p] > L[a] and L[p+1:t].min() >= L[p]]
            if not ps or L[a+1:t].min() < L[a]: continue
            p = min(ps, key=lambda p: (L[p] - L[a]) / (p - a)); r = ln(L, a, p); k = np.arange(p + 1, t)
            if len(k) and (C[k] < at(r, k) * .99).any(): continue
            if C[t] < at(r, t) * .985 and n - t >= 5 and (C[t:] < at(r, np.arange(t, n)) * 1.02).mean() > .6: cand.append((p - a, r, t)); 
    cand = [z for z in cand if -.03 <= at(z[1], n-1) / c - 1 <= .08]
    if cand: out.append(("깨진", max(cand, key=lambda z: z[0])[1]))
    a = int(np.argmax(H))
    if a <= n - 15:
        ps = [p for p in highs if p > a + 8 and L[a:p+1].min() <= H[a] * .95 and H[p] >= L[a:p+1].min() * 1.03 and H[p+1:].max() <= H[p] * 1.03]
        if ps:
            p = max(ps, key=lambda p: (H[p] - H[a]) / (p - a)); r = ln(H, a, p); k = np.arange(p + 1, n)
            if abs(at(r, n-1) / c - 1) <= .10 and r[1] < 0 and (C[a+1:p] <= at(r, np.arange(a+1, p)) * 1.003).all(): out.append(("하락", r))
    hz = []                                                                       # 가로 저항 (여러 번 두드린 고점 묶음 또는 화면 최고점)
    for q in highs:
        if H[q] < c * .995 or H[q] > c * 1.08 or C[q+1:].max() > H[q] * 1.005: continue
        tp = [q]
        for z in highs:
            if z > tp[-1] and abs(H[z] / H[q] - 1) <= .01 and L[tp[-1]:z].min() <= H[q] * .97: tp.append(z)
        hz.append((len(tp), -q, q, tp))
    if hz: b = max(hz); out.append(("가로", (H[b[2]], 0.0, b[2], b[2]), b[3]))
    if outhigh > H.max() * 1.003 and outhigh <= c * 1.07: out.append(("밖", (outhigh, 0.0, 0, 0)))
    return out
NAME = dict(가로="가로 저항", 하락="꼭지에서 내려오는 선", 깨진="깨진 지지선", 지지="지금 지지선", 밖="화면 밖 전고점")
def draw(x, ls, title, fn, dpi=200):
    H, L = x.h.values, x.l.values; n = len(x); c = x.c.iloc[-1]; R = n + 5; fig, ax = plt.subplots(figsize=(12, 6.75), dpi=dpi)
    for k in range(n):
        r = x.iloc[k]; q = "#00b894" if r.c >= r.o else "#ec4647"; ax.vlines(k, r.l, r.h, color=q, lw=1); ax.add_patch(plt.Rectangle((k-.36, min(r.o, r.c)), .72, max(abs(r.c-r.o), c * .0004), color=q))
    lab = []
    for z in ls:
        r = z[1]; f = lambda i: r[0] + r[1] * (i - r[2]); ax.plot([r[2], R], [f(r[2]), f(R)], color=COL[z[0]], lw=2, zorder=3, ls=(0, (5, 3)) if z[0] == "밖" else "-"); lab.append([f(R), f(n - 1), z[0]])
        if z[0] not in ("밖", "가로"):
            for p in (r[2], r[3]): ax.plot(p, f(p), "o", ms=9, mfc="white", mec=COL[z[0]], mew=2, zorder=5)
        if z[0] == "가로":
            for p in z[2]: ax.plot(p, H[p], "o", ms=9, mfc="white", mec=COL["가로"], mew=2, zorder=5)
    lab.sort(key=lambda t: -t[0]); lo, hi = L.min(), max(H.max(), max(t[0] for t in lab)); gap = (hi - lo) * .062; y = [t[0] for t in lab]
    for _ in range(50):
        for i in range(len(y) - 1):
            if y[i] - y[i+1] < gap: m = (y[i] + y[i+1]) / 2; y[i], y[i+1] = m + gap / 2, m - gap / 2
    for i, (t, yy) in enumerate(zip(lab, y)): ax.text(R + 1, yy, f"{'①②③④⑤'[i]} {NAME[t[2]]} {t[1]:,.0f}", fontsize=11.5, color=INK, va="center")
    ax.set_xlim(-2, n + 48); ax.set_ylim(lo - (hi - lo) * .05, hi + (hi - lo) * .07); ax.set_xticks([]); ax.grid(axis="y", color="#e6e6e6", lw=.8); ax.set_axisbelow(True)
    for z in ("top", "right"): ax.spines[z].set_visible(False)
    for z in ("left", "bottom"): ax.spines[z].set_color("#cccccc")
    ax.tick_params(colors="#666666", labelsize=11); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")); ax.set_title(title, loc="left", fontsize=14, fontweight="bold", color=INK)
    fig.tight_layout(); fig.savefig(fn, facecolor="white"); plt.close(fig); return [(f"{'①②③④⑤'[i]}", NAME[t[2]], round(t[1], 1), f"{t[1]/c-1:+.1%}") for i, t in enumerate(lab)]
if __name__ == "__main__":
    rng = np.random.default_rng(); seen = (("2011-05-01", "2012-01-31"), ("2019-02-01", "2019-12-31"), ("2022-08-01", "2023-10-31"), ("2015-11-01", "2017-01-31"), ("2025-12-01", "2026-12-31")); S0 = D.index.searchsorted(pd.Timestamp("2000-06-01")); got, yrs = [], set(); tries = 0
    while len(got) < 9 and tries < 900:
        tries += 1; e = int(rng.integers(S0 + N, len(D) - AFT - 1)); d = D.index[e]
        if d.year in yrs or any(pd.Timestamp(a) <= d <= pd.Timestamp(b) for a, b in seen): continue
        w = D.iloc[e-N:e]
        if (w.o == w.c).mean() > .02 or w.h.max() / w.l.min() > 1.5: continue
        s = 1000 / w.c.iloc[0] * rng.uniform(.6, 1.8); x = (w * s).reset_index(drop=True); ls = find(x, D.h.iloc[max(0, e-1300):e-N].max() * s); c = x.c.iloc[-1]
        near = [z for z in ls if z[0] != "밖" and abs((z[1][0] + z[1][1] * (N - 1 - z[1][2])) / c - 1) <= .015]
        if len(ls) < 3 or not near: continue
        yrs.add(d.year); got.append(dict(e=e, s=s, x=x, ls=ls))
    pd.to_pickle(got, f"{SP}/set1/pool.pkl"); print("뽑음", len(got), "시도", tries)
    for i, g in enumerate(got): print(i, "종가", round(g["x"].c.iloc[-1], 1), draw(g["x"], g["ls"], f"{i}", f"{SP}/set1/p{i}.png", 60))
    from PIL import Image
    ims = [Image.open(f"{SP}/set1/p{i}.png") for i in range(len(got))]; w, h = ims[0].size; M = Image.new("RGB", (w * 3, h * 3), "white")
    for i, im in enumerate(ims): M.paste(im, ((i % 3) * w, (i // 3) * h))
    M.save(f"{SP}/set1/pool.png")
