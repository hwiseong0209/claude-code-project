import sys, json, time, os, warnings, urllib.request, numpy as np, pandas as pd; warnings.filterwarnings("ignore"); SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import win55 as W
def get(t):
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=800000000&period2={int(time.time())}&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; d = pd.DataFrame(dict(o=q["open"], h=q["high"], l=q["low"], c=q["close"]), index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)).dropna(); return d[~d.index.duplicated(keep="last")]
P = f"{SP}/day/etf15.pkl"
if not os.path.exists(P): pd.to_pickle({"SOXX": W.SO, "QQQ": W.Z["QQQ"], "SPY": W.Z["SPY"], **{t: get(t) for t in ("DIA", "IWM", "MDY", "XLK", "XLF", "XLE", "XLV", "XLY", "XLI", "XLB", "XLP", "XLU")}, "VIX": get("%5EVIX")}, P)
E = pd.read_pickle(P); V = E.pop("VIX").c
def rsi2(c): d = c.diff(); u, v = d.clip(lower=0).ewm(alpha=.5, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=.5, adjust=False).mean(); return 100 - 100 / (1 + u / v.replace(0, 1e-12))
def go(D, S, X, scale=False, maxn=None, stop=None, lev=3):
    C, L, O = D.c.values, D.l.values, D.o.values; S, X = S.fillna(False).values, X.fillna(False).values; n = len(C); i = 200; out = []; w = (.1, .2, .3, .4)
    while i < n - 1:
        if not S[i]: i += 1; continue
        f = w[0] if scale else 1.; cash = 1 - f - .001 * f; pos = f; k = 1; last = C[i]; low = 1.; j = i
        while j < n - 1:
            j += 1
            if stop and L[j] <= C[i] * (1 - stop): p = min(O[j], C[i] * (1 - stop)); pos *= 1 + lev * (p / C[j-1] - 1); break
            low = min(low, cash + pos * (1 + lev * (L[j] / C[j-1] - 1))); pos *= 1 + lev * (C[j] / C[j-1] - 1) - .01 / 252
            if X[j] or (maxn and j - i >= maxn): break
            if scale and k < 4 and C[j] < last: a = w[k]; cash -= a * 1.001; pos += a; last = C[j]; k += 1
        out.append((D.index[i], D.index[j], j - i, cash + pos * .999 - 1, low - 1)); i = max(j, i + 1)
    t = pd.DataFrame(out, columns=["d", "e", "n", "r", "low"]); return t[t.d >= "2000"]
R = {}
for t, D in E.items():
    c = D.c; r = rsi2(c); ma = c.rolling(200).mean(); x5 = c > c.rolling(5).mean(); ibs = (c - D.l) / (D.h - D.l); v = V.reindex(D.index).ffill(); b = r < 10
    R[t] = {"기본": go(D, b, x5), "200일선 위에서만": go(D, b & (c > ma), x5), "RSI2<5": go(D, r < 5, x5), "매도 RSI2>70": go(D, b, r > 70), "그날 바닥권 마감": go(D, b & (ibs < .2), x5), "VIX 10일평균+5%": go(D, b & (v > 1.05 * v.rolling(10).mean()), x5), "VIX 30 넘으면 쉬기": go(D, b & (v <= 30), x5), "10·20·30·40 나눠 사기": go(D, b, x5, scale=True), "10일 지나면 정리": go(D, b, x5, maxn=10), "본주 -15% 재난 손절": go(D, b, x5, stop=.15)}
pd.to_pickle(R, f"{SP}/day/know.pkl"); B = {t: R[t]["기본"] for t in R}
for k in R["SOXX"]:
    a = R["SOXX"][k]; A = pd.concat([R[t][k] for t in R if t != "SOXX"]); wn = sum((R[t][k].r > 0).mean() > (B[t].r > 0).mean() for t in R); mn = sum(R[t][k].r.mean() > B[t].r.mean() for t in R); ws = sum(R[t][k].r.min() > B[t].r.min() for t in R); rec = a[a.d >= "2024-12-22"]
    print(f"{k:16s} 속슬 {W.f(a)} 최악 {a.r.min()*100:.0f}% 보유중 {a.low.min()*100:.0f}% 최근2년 {W.f(rec)} | 나머지14 {W.f(A)} 최악 {A.r.min()*100:.0f}% | 기본보다 나은 개수 승률 {wn} 평균 {mn} 최악 {ws} /15")
