"""무작위 구간 퀴즈 (주봉 5년, 날짜 가림). 정답은 파일에만 저장."""
import sys, json, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.font_manager as fm
sys.path[:0] = ["/home/user/quant/bot"]; import nasdaq_bot as NB
SP, tag = sys.argv[1], sys.argv[2]
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"
j = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/%5EIXIC?period1={int(pd.Timestamp('1996-01-01').timestamp())}&period2={int(pd.Timestamp('2026-12-01').timestamp())}&interval=1d")["chart"]["result"][0]; q = j["indicators"]["quote"][0]
D = pd.DataFrame(dict(o=q["open"], h=q["high"], l=q["low"], c=q["close"]), index=pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna()
used = ["2018-01-26", "2011-07-29", "2019-09-06", "2012-11-23", "2004-05-07", "2008-01-18", "2014-12-12", "2023-02-03"]
rng = np.random.default_rng()
# 이미 보여준 화면(정답 포함)에 뒤 결과가 들어간 구간은 제외
seen = [("1999-05-01", "2004-08-15"), ("2003-01-01", "2008-04-25"), ("2007-11-01", "2013-03-01"), ("2009-12-01", "2015-03-20"), ("2013-01-01", "2018-05-01"), ("2019-02-01", "2019-10-20"), ("2018-02-01", "2023-05-20"), ("2025-04-01", "2026-12-31")]
W0, TL = pd.read_pickle(f"{SP}/tp/top_lines.pkl"); cand = []
for t in range(1540, len(W0) - 13):            # 하락 전 최고점 선에 다가온 주에서 끝나는 구간만
    if W0.index[t - 1] < pd.Timestamp("2001-06-01") or TL[t] is None: continue
    m, c = TL[t][:2]; v = m * (t - 1) + c; back = [W0.c.iloc[u] <= (m * u + c) * 0.94 for u in range(t - 27, t - 1)]
    if W0.h.iloc[t - 1] >= v * 0.97 and W0.c.iloc[t - 1] <= v * 1.01 and any(back) and not any(pd.Timestamp(p) <= W0.index[t - 1] + pd.Timedelta(weeks=6) and W0.index[t - 1] <= pd.Timestamp(q) for p, q in seen):
        a = TL[t][2]; dep = W0.l.iloc[a:t].min() / W0.h.iloc[a] - 1
        if 8 <= t - 1 - a <= 130 and dep <= -0.15: cand.append(W0.index[t - 1])
grp = {}
for d in cand: grp.setdefault(d.year, []).append(d)      # 해를 먼저 고르고 그 안에서 주를 고름
end = grp[sorted(grp)[rng.integers(len(grp))]]; end = end[rng.integers(len(end))]
W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna()
k = W.index.searchsorted(end, side="right"); x = W.iloc[k - 260:k]; full = W.iloc[k - 260:k + 13]; n = len(x)
print("후보 주", len(cand), "해", len(grp))
def draw(z, fn, title, cut=None):
    fig, ax = plt.subplots(figsize=(12, 6.75), dpi=200); fig.patch.set_facecolor("#ffffff")
    for i in range(len(z)):
        col = "#00b894" if z.c.iloc[i] >= z.o.iloc[i] else "#ec4647"
        ax.vlines(i, z.l.iloc[i], z.h.iloc[i], color=col, lw=0.8)
        ax.add_patch(plt.Rectangle((i - 0.36, min(z.o.iloc[i], z.c.iloc[i])), 0.72, max(abs(z.c.iloc[i] - z.o.iloc[i]), z.c.iloc[i] * 0.0004), color=col))
    if cut: ax.axvline(cut - 0.5, color="#191919", lw=1, ls=(0, (4, 3)))
    ax.set_xlim(-2, n + 16); ax.set_title(title, loc="left", fontsize=13, fontweight="bold", color="#191919")
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color("#cccccc")
    ax.set_xticks([]); ax.tick_params(colors="#666666", labelsize=10); ax.grid(axis="y", color="#e6e6e6", lw=0.8)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
    fig.tight_layout(); fig.savefig(fn, facecolor="#ffffff"); plt.close(fig)
draw(x, f"{SP}/tl/quiz_{tag}.png", f"작도 연습 {tag} · 나스닥종합 주봉 {n}개 (날짜 가림, 오른쪽 빈칸 = 다음 13주)")
draw(full, f"{SP}/tl/quiz_{tag}_answer.png", f"작도 연습 {tag} · 정답 (점선 오른쪽 = 그 뒤 실제)", cut=n)
D.to_pickle(f"{SP}/tl/quiz_{tag}_daily.pkl")
json.dump(dict(start=str(x.index[0].date()), end=str(x.index[-1].date()), last_close=float(x.c.iloc[-1])), open(f"{SP}/tl/quiz_{tag}_key.json", "w"))
print("ok", n, "봉 (날짜는 파일에만 저장)")
