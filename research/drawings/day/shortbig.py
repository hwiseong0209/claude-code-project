import sys, json, urllib.request, numpy as np, pandas as pd; from multiprocessing import Pool; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import pipe as P, tri9 as T3, stp as S, part as Pt
A = "SOXX NVDA AMD AVGO QQQ MU SNDK SMH TSM INTC MRVL LRCX AMAT KLAC ARM QCOM ASML TSLA XLK SPY AAPL MSFT META AMZN GOOGL PLTR NFLX".split(); T3.LIM.update({"240m": (30, 24), "1d": (30, 24)}); Pt.LIM.update({"240m": 30, "1d": 30})
def dly(t):
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1609459200&period2=1798000000&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; f = np.array(r["indicators"]["adjclose"][0]["adjclose"], float) / np.array(q["close"], float); return pd.DataFrame({k[0]: np.array(q[k], float) * (f if k != "volume" else 1) for k in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize()).dropna()
def job(a):
    t, iv = a; D = dly(t) if iv == "1d" else P.frames(t, "A", {})[0][(t, "5m")].resample("4h").agg(P.ag).dropna(subset=["o"]); x = T3.run(D, iv, t, hi=99)
    if not len(x) or "j" not in x: return pd.DataFrame()
    x = x[x.touch.astype(bool) & (x.dist < 0) & (x["size"] <= 1.5)].reset_index(drop=True); O, H, L, C = (D[k].values for k in "ohlc"); up = C > pd.Series(C).rolling(200).mean().values; rng = np.random.default_rng(3); lim = 30; out = []
    for r in x.itertuples():
        j, sd, i = int(r.j), int(r.sd), int(r.i); px = min(O[j], r.et) if sd > 0 else max(O[j], r.et); lo, hi = sorted((r.top, r.bot)); tp = (lo if sd > 0 else hi) + sd * 2 * (hi - lo); z1 = min(r.zb, L[i-1]) if sd > 0 else max(r.zb, H[i-1]); w = np.arange(210, len(C) - lim - 2); w = w[up[w] == (r.trend == (sd > 0))]; w = rng.choice(w, min(150, len(w)), replace=False) if len(w) else w
        out.append(dict(tk=t, iv=iv, sd=sd, d=D.index[j], trend=r.trend, R=100 * S.go("a", 0, O, H, L, C, j, px, z1, tp, 0, 0, sd, lim), rR=100 * np.mean([S.go("a", 0, *(q[e+1:e+1+lim] * px / C[e] for q in (O, H, L, C)), 0, px, z1, tp, 0, 0, sd, lim) for e in w]) if len(w) else np.nan))
    return pd.DataFrame(out)
if __name__ == "__main__":
    with Pool(4) as p: y = pd.concat(p.map(job, [(t, iv) for iv in ("240m", "1d") for t in A], chunksize=1)).reset_index(drop=True)
    y = y[(y.iv == "240m") | (y.d >= "2021-12-23")]; f = lambda b: f"{len(b)}번 승률 {(b.R > 0).mean():.0%} 평균 {b.R.mean():+.2f}% (아무 때 {b.rR.mean():+.2f}) 이길때 {b.R[b.R > 0].mean():+.1f} 질때 {b.R[b.R <= 0].mean():+.1f}" if len(b) else "0번"
    for iv in ("240m", "1d"):
        for l, sd in (("숏", -1), ("롱", 1)): b = y[(y.iv == iv) & (y.sd == sd)]; print(iv, l, "추세 방향", f(b[b.trend]), "| 추세 안 봄", f(b))
    print(y[(y.tk == "SOXX")].round(2).to_string())
