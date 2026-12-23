import sys, json, os, time, urllib.request, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor; from multiprocessing import Pool; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/pf"); import eng; P = f"{SP}/pf/y1h.pkl"; FEE = .0008
USED = set("SOXX SMH QQQ XLK LRCX AMAT KLAC ARM QCOM ASML TSLA NVDA AMD AVGO TSM INTC MRVL MU SNDK SPY AAPL MSFT META AMZN GOOGL PLTR NFLX IWM DIA".split())
def get(t):
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=730d&interval=60m&includePrePost=false", headers={"User-Agent": "Mozilla/5.0"}), timeout=25))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; d = pd.DataFrame(dict(o=q["open"], h=q["high"], l=q["low"], c=q["close"]), index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York")).dropna(); hm = d.index.hour * 60 + d.index.minute; d = d[(hm >= 570) & (hm < 960)]; return t, d[~d.index.duplicated(keep="last")]
    except Exception as e: return t, None
if not os.path.exists(P):
    U = [t for t in pd.read_pickle(f"{SP}/pro/stk.pkl") if t not in USED] + ["QQQ", "NVDA", "SOXX"]
    with ThreadPoolExecutor(6) as ex: pd.to_pickle({t: d for t, d in ex.map(get, U) if d is not None and len(d) > 1500}, P)
def rs(d): return d.resample("120min", offset="90min").agg(dict(o="first", h="max", l="min", c="last")).dropna()
def one(a):
    t, d, lims = a; D = rs(d); O, H, L, C = (D[k].values for k in "ohlc"); tr = np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]]))); at = pd.Series(tr).rolling(14).mean().values; ma = D.c.rolling(200).mean().values; m5 = D.c.rolling(5).mean().values; n = len(C); out = []; rng = np.random.default_rng(7)
    for i in range(200, n - 12):
        g = O[i] > H[i-1] and C[i] > ma[i]; rd = C[i] > ma[i] and rng.random() < .25
        if not (g or rd): continue
        for lim in lims:
            p = C[i] - lim * at[i]; j = i + 1; s = L[i] - .02 * at[i]
            if L[j] > p: continue
            P_ = min(O[j], p)
            if not s < P_ * .9995: continue
            r = None
            for k in range(1, 11):
                b = i + k
                if L[b] <= s: r = (s if k == 1 else min(O[b], s)) / P_ - 1; break
                if k == 10 or C[b] > m5[b]: r = C[b] / P_ - 1; break
            out.append((t, D.index[i], "갭" if g else "아무", lim, r - FEE, P_ / s - 1, k))
    return out
def g(a):
    r = a.r; w, l = r[r > 0], r[r <= 0]
    if len(w) < 3 or len(l) < 3: return f"{len(r)}번"
    dd = r.groupby(a.d.dt.date).mean(); return f"{len(r):4d}번 {len(w)/len(r):.0%} {w.mean()/-l.mean():.2f}:1 {r.mean()*100:+.2f}% t{dd.mean()/(dd.std()/np.sqrt(len(dd))):+.1f}"
if __name__ == "__main__":
    Y = pd.read_pickle(P); X = {t: d for t, d in Y.items() if t not in USED}; print("종목", len(X), "봉", min(len(d) for d in X.values()), [d.index[0].date() for d in list(X.values())[:1]], rs(Y["QQQ"]).index[:5].strftime("%H:%M").tolist())
    with Pool(4) as p: A = pd.DataFrame(sum(p.map(one, [(t, d, (1.,)) for t, d in X.items()]), []), columns=["t", "d", "k", "lim", "r", "risk", "n"])
    A.to_pickle(f"{SP}/pf/big.pkl"); a = A[A.k == "갭"]; print("★ 갭상승 되돌림", g(a), f"손절폭 {a.risk.median()*100:.2f}% 보유 {a.n.mean():.1f}봉"); print("   아무 봉", g(A[A.k == "아무"]))
    c = pd.Timestamp("2025-12-22", tz="America/New_York"); print("   앞", g(a[a.d < c]), "| 뒤", g(a[a.d >= c])); print("   이길때", f"{a.r[a.r>0].mean()*100:+.2f} 질때 {a.r[a.r<=0].mean()*100:+.2f}", "큰 10개 빼면", f"{a.r.sort_values()[:-10].mean()*100:+.2f}%")
