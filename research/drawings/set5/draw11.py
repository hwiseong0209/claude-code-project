import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/sf"); import run as R
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"
def draw(t, e, s, top, bot, sup, title, fn, after=0, marks=(), LB=104):
    D, W, LN = R.load(SP, t); x = W.iloc[e-LB+1:e+1+after] * s; f0 = e - LB + 1; N = LB; T = len(x); fig, ax = plt.subplots(figsize=(13.4, 7.4), dpi=150); X = np.arange(T); o, h, l, c = (x[k].values for k in "ohlc"); up = c >= o; col = np.where(up, "#0ab39c", "#ef4444")
    if after: ax.axvspan(N - .5, T - .5, color="#f4f4f1", lw=0, zorder=0)
    ax.vlines(X, l, h, color=col, lw=1.1); ax.bar(X, np.maximum(np.abs(c - o), h.max() * 4e-4), bottom=np.minimum(o, c), width=.72, color=col); H, L = W.h.values, W.l.values; end = max(T, N) + 3
    if sup[0] == "가로":
        sw = [(i, p) for i in range(max(4, f0), e - 4) for p, ex in ((H[i], H[i-4:i+5].max()), (L[i], L[i-4:i+5].min())) if p == ex and abs(p / sup[1] - 1) <= .02]; x0 = min([i for i, _ in sw], default=e - 60) - f0; ax.plot([x0, end], [sup[1] * s] * 2, color="#6b3fa0", lw=2); yv = sup[1] * s
    else:
        m, k, a, b = LN[e]; sw = [(p, L[p]) for p in (a, b) if p >= f0]; xs = np.array([max(a, f0), f0 + end]); ax.plot(xs - f0, (m * xs + k) * s, color="#6b3fa0", lw=2); yv = (m * xs[1] + k) * s
    ax.scatter([i - f0 for i, _ in sw], [p * s for _, p in sw], s=70, facecolor="white", edgecolor="#6b3fa0", lw=2, zorder=5); r = max(T, N) + (2 if after else 14); ax.fill_between([N - 2.5, r], bot * s, top * s, color="#2a78d6", alpha=.22, lw=0)
    F = lambda v: f"{v:,.0f}"; ys = sorted([[(top + bot) / 2 * s, f"FVG {F(bot*s)}~{F(top*s)}"], [yv, f"{'지지대' if sup[0]=='가로' else '지지선'} {F(sup[1]*s)}"]]); g = (h.max() - l.min()) * .04
    if ys[1][0] - ys[0][0] < g: q = (ys[0][0] + ys[1][0]) / 2; ys[0][0], ys[1][0] = q - g / 2, q + g / 2
    for y, tx in ys: ax.text(max(r, end) + .8, y, tx, va="center", fontsize=13, color="#222")
    for px, py, tx, dy in marks: ax.annotate(tx, (px, py), xytext=(0, dy), textcoords="offset points", ha="center", va="center", fontsize=12.5, color="#222", arrowprops=dict(arrowstyle="-", color="#888", lw=1))
    ax.set_xlim(-2, max(r, end) + 22); ax.set_xticks([]); ax.grid(axis="y", color="#e5e5e5", lw=.8); ax.set_axisbelow(True); [ax.spines[k].set_visible(False) for k in ("top", "right", "left")]; ax.tick_params(axis="y", length=0, labelsize=11, labelcolor="#666"); ax.yaxis.set_major_formatter(lambda v, p: F(v)); ax.set_title(title, loc="left", fontsize=15); fig.tight_layout(); fig.savefig(fn); plt.close(fig)
if __name__ == "__main__":
    q = pd.read_pickle(f"{SP}/sf/sent.pkl")[10]; r = q["r"]; s = q["s"]; e = r["i"] + 1; W = R.load(SP, r["t"])[1]; w = W.iloc[e+1:e+27] * s
    p = lambda d: 104 + w.index.get_loc(w.index[w.index >= d][0])
    draw(r["t"], e, s, r["top"], r["bot"], r["sup"], "10번 결과: 다우, 2022년 7월 (회색이 그 뒤 6개월)", f"{SP}/sf/result_10.png", 26, [(p("2022-08-30"), r["top"] * s, "여기서 샀으면", 95), (p("2022-09-22"), r["st"] * s, "첫 캔들 저점 1,543\n손절 −13.6%", -120)])
    c = pd.read_pickle(f"{SP}/sf/cand11.pkl"); z = c[(c.end >= "2024-08-01") | ((c.end >= "2023-06-01") & c.t.isin(["RUT", "IXIC", "SOX"]))]; print("고를 수 있는 것", len(z)); j = z.sample(1).iloc[0]; e = j.i + 1; W = R.load(SP, j.t)[1]; s = 1000 * np.random.default_rng().uniform(1.2, 3) / W.c.iloc[e]
    draw(j.t, e, s, j.top, j.bot, j["sup"], "11번 (주봉 2년, 미국 지수, 이름과 날짜, 가격은 가림)", f"{SP}/sf/week_11.png"); k = W.iloc[j.i-1:j.i+2] * s
    print("11 지금", round(W.c.iloc[e] * s), "FVG", round(j.bot * s), round(j.top * s), j["sup"][0], round(j["sup"][1] * s), "첫저점", round(j.st * s), "몸통", (k.c - k.o).abs().round(1).tolist(), "꼬리까지", (k.h - k.l).round(1).tolist()); S = {10: q, 11: dict(r=j.to_dict(), s=s, end=j.end)}; pd.to_pickle(S, f"{SP}/sf/sent.pkl")
