import sys, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor; SP = sys.argv[1]; exec(open(f"{SP}/ma5/day.py").read().split('if __name__')[0])
TK = "SOXX SMH QQQ SPY IWM XLK NVDA AMD MU AVGO TSM INTC MRVL QCOM AMAT LRCX KLAC ASML TXN ON MCHP TSLA AAPL MSFT META AMZN GOOGL NFLX".split()
with ThreadPoolExecutor(6) as ex: D = dict(zip(TK, ex.map(get, TK)))
def prep(d):
    c = d.c; pc = c.shift(); atr = (pd.concat([d.h - d.l, (d.h - pc).abs(), (d.l - pc).abs()], axis=1).max(axis=1).rolling(20).mean() / c).values; return dict(dv=(c / c.rolling(5).mean() - 1).values, atr=atr, up=(c > c.rolling(200).mean()).values)
x = D["SOXX"]; w = prep(x); y5 = (x.index >= "2021-12-22") & (x.index <= "2026-12-21"); m = np.nanmedian(w["atr"][y5]); K4, K5 = .04 / m, .05 / m; print("SOXX 하루폭 중간값", f"{m:.2%}", "4% =", round(K4, 2), "배, 5% =", round(K5, 2), "배"); rng = np.random.default_rng(4); ALL = []
for t in TK:
    d = D[t][D[t].index <= "2026-12-21"]; w = prep(d); O, H, L, C = (d[k].values.astype(float) for k in "ohlc"); ok = np.asarray(d.index >= "2021-12-22")
    for sd, K, sm in ((1, K4, 2), (1, K4, 1), (-1, K5, 1)):
        for i, r, k in trade(O, H, L, C, np.flatnonzero(ok & (w["dv"] * sd <= -K * w["atr"])), sd, sm): ALL.append((t, sd, sm, "신호", d.index[i], r, k, bool(w["up"][i])))
        Dm = np.nanmedian(w["atr"][ok]) * K * 1.15
        for i, r, k in trade(O, H, L, C, np.sort(rng.choice(np.flatnonzero(ok), 400, replace=False)), sd, sm, Dm): ALL.append((t, sd, sm, "아무", d.index[i], r, k, bool(w["up"][i])))
A = pd.DataFrame(ALL, columns=["t", "sd", "sm", "k", "d", "r", "n", "up"])
for (sd, sm), a in A.groupby(["sd", "sm"], sort=False):
    s, b = a[a.k == "신호"], a[a.k == "아무"]; o = s[s.t != "SOXX"]; y = o.groupby("d").r.mean(); print("■", "롱" if sd > 0 else "숏", f"손절 {sm}배 | SOXX(변동폭 기준)", g(s[s.t == "SOXX"].r), "| 나머지 27", g(o.r), f"아무 날 {b.r.mean()*100:+.2f} t{y.mean()/(y.std()/np.sqrt(len(y))):+.1f} 플러스 종목 {(o.groupby('t').r.mean() > 0).sum()}/27")
    print("    나머지: 앞3년", g(o[o.d < '2024-12-22'].r), "뒤2년", g(o[o.d >= '2024-12-22'].r), "| 200일선 위", g(o[o.up].r), "아래", g(o[~o.up].r), "|", {q: round(z.mean() * 100, 1) for q, z in o.r.groupby(o.d.dt.year)})
d = D["SOXX"]; e = d[d.index <= "2026-12-21"]; w = prep(e); O, H, L, C = (e[k].values.astype(float) for k in "ohlc"); ok = np.asarray(e.index >= "2021-12-22")
for sd, xx, sm in ((1, .04, 2), (1, .04, 1), (-1, .05, 1)):
    t = trade(O, H, L, C, np.flatnonzero(ok & (w["dv"] * sd <= -xx)), sd, sm); s = pd.DataFrame(t, columns=["i", "r", "k"]); s["d"] = e.index[s.i]; s["up"] = w["up"][s.i]; print("SOXX", sd, xx, sm, g(s.r), "| 200일선 위", g(s.r[s.up]), "| 아래", g(s.r[~s.up]), "|", {q: (len(z), round(z.mean() * 100, 1)) for q, z in s.r.groupby(s.d.dt.year)}, "보유", round(s.k.mean(), 1), "최악", s.sort_values("r").head(3)[["d", "r"]].assign(d=lambda a: a.d.dt.strftime("%y-%m-%d")).round(3).values.tolist())
    c = (1 + s.r).cumprod(); c3 = (1 + 3 * s.r).cumprod(); print("     5년 누적 1배", f"{c.iloc[-1]-1:+.0%} 낙폭 {(c/c.cummax()-1).min():.0%}", "3배", f"{c3.iloc[-1]-1:+.0%} 낙폭 {(c3/c3.cummax()-1).min():.0%}")
c = d.c.values; a4 = c[-5:-1].mean(); p = .96 * .8 * a4 / (1 - .96 * .2); print("지금", d.index[-1].date(), round(c[-1], 2), f"5일선 {np.mean(c[-5:]):.2f} ({c[-1]/np.mean(c[-5:])-1:+.1%})", "오늘 -4% 되는 종가", round(p, 2), "내일 목표(앞 4일 평균)", round((c[-4:-1].sum() + p) / 4, 2), "최근 종가", c[-6:].round(2))
