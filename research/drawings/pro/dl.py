import sys, json, time, urllib.request, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor; SP, k = sys.argv[1], int(sys.argv[2]); U = pd.read_pickle(f"{SP}/all/uni.pkl")["T"].tolist()[k::4]
def get(t):
    for a in range(3):
        try: r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query{1 + k % 2}.finance.yahoo.com/v8/finance/chart/{t.replace('.', '-').replace('/', '-')}?period1=915000000&period2={int(time.time())}&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; d = pd.DataFrame({x[0]: q[x] for x in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)).dropna().astype("float32"); d = d[~d.index.duplicated(keep="last")]; return t, d[d.index <= "2026-12-21"]
        except Exception as e: time.sleep(1.5 * (a + 1))
    return t, None
t0 = time.time()
with ThreadPoolExecutor(4) as ex: D = {t: d for t, d in ex.map(get, U) if d is not None and len(d) > 80}
pd.to_pickle(D, f"{SP}/all/d{k}.pkl"); print(k, len(U), "->", len(D), round(time.time() - t0), "초")
