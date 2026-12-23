import json, urllib.request, time, sys, pandas as pd, numpy as np
SP = sys.argv[1]
def j(u): return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20))

def y(t, rg, iv, pp="true"):
    r = j(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range={rg}&interval={iv}&includePrePost={pp}")["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    return pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("Asia/Seoul")).dropna()
D = {}
for t, rg, iv in (("KORU", "60d", "5m"), ("EWY", "60d", "5m"), ("005930.KS", "60d", "5m"), ("000660.KS", "60d", "5m"), ("^KS200", "60d", "5m"), ("KORU", "5d", "1m"), ("005930.KS", "5d", "1m"), ("000660.KS", "5d", "1m"), ("005930.KS", "730d", "60m"), ("000660.KS", "730d", "60m"), ("KORU", "730d", "60m"), ("KORU", "10y", "1d"), ("^KS11", "10y", "1d")):
    try: D[t, iv] = y(t, rg, iv); d = D[t, iv]; m = d.between_time("09:00", "09:59"); print(t, iv, len(d), d.index[0], d.index[-1], "| 9시대 봉", len(m), "날", len(set(m.index.date)), "9시대 거래량 중간값", m.v.median() if len(m) else None)
    except Exception as x: print(t, iv, "실패", str(x)[:80])
pd.to_pickle(D, f"{SP}/koru/y.pkl"); k = D["KORU", "5m"]; print(k.between_time("08:30", "10:30").tail(20)); print(D["KORU", "1d"].tail(12).round(2).to_string())
