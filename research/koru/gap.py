import sys, json, urllib.request, pandas as pd; g = {}
for n, t in (("삼", "005930.KS"), ("닉", "000660.KS"), ("현", "005380.KS")):
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=3y&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    d = pd.DataFrame({"o": q["open"], "c": q["close"]}, index=[z.date() for z in pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("Asia/Seoul")]).dropna(); d = d[~d.index.duplicated(keep="last")]; g[n] = d.o / d.c.shift() - 1
G = pd.DataFrame(g).dropna(); G = G[G.index >= pd.Timestamp("2024-12-24").date()]; G.to_pickle(f"{sys.argv[1]}/koru/G1d.pkl"); print(len(G), (G.tail(4) * 100).round(1).to_string())
