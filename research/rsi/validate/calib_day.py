import json, urllib.request as U, pandas as pd
def day(s):
    j = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&period1=1262304000&period2=1798300000", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = j["indicators"]["quote"][0]; d = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close")}, index=pd.to_datetime(j["timestamp"], unit="s").normalize()); return d.dropna()
