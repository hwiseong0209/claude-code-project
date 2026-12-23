import sys, json, urllib.request, numpy as np, pandas as pd
from concurrent.futures import ThreadPoolExecutor
SP = sys.argv[1]
def get(a):
    t, iv, rg, pp = a; u = f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range={rg}&interval={iv}&includePrePost={pp}"
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=45))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
        d = pd.DataFrame({k: q[n] for k, n in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close"), ("v", "volume"))}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York")).dropna(); d = d[~d.index.duplicated()]
        b = pd.concat([d.o, d.c], axis=1); hi, lo = b.max(axis=1), b.min(axis=1); m = (hi - lo).rolling(50, min_periods=5).mean() + hi * .001; d["h"] = np.minimum(d.h, hi + 6 * m); d["l"] = np.maximum(d.l, lo - 6 * m)   # 장전·장후 튄 꼬리 자르기
        return (t, iv), d
    except Exception as e: return (t, iv), str(e)[:80]
J = [(t, iv, rg, pp) for t in ("SOXL", "TQQQ", "NVDA", "AMD", "MU", "AVGO", "SMH", "TSM") for iv, rg, pp in (("5m", "60d", "true"), ("15m", "60d", "true"), ("60m", "730d", "false"))] + [("SOXL", "1m", "7d", "true"), ("SOXL", "2m", "60d", "true")]
with ThreadPoolExecutor(8) as ex: X = dict(ex.map(get, J))
for k, d in X.items(): print(k, d if isinstance(d, str) else (len(d), str(d.index[0])[:16], str(d.index[-1])[:16]))
pd.to_pickle({k: d for k, d in X.items() if not isinstance(d, str)}, f"{SP}/day/bars.pkl")
