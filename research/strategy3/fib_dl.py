"""fib.py 자료: US-Stock-Symbols(섹터·지금 시가총액·이름) + 야후 일봉(2023-01~). 지금 300억 달러 이상, 섹터 있음, 우선주·채권·워런트 등 뺌."""
import sys, json, time, urllib.request as U, pandas as pd; from concurrent.futures import ThreadPoolExecutor as TP; SP = sys.argv[1]
R = []
for x in ("nasdaq", "nyse", "amex"): R += [(q["symbol"].strip().replace("/", "-"), q.get("sector") or "", float(q["marketCap"] or 0), q.get("name") or "") for q in json.load(U.urlopen(f"https://raw.githubusercontent.com/rreichel3/US-Stock-Symbols/main/{x}/{x}_full_tickers.json", timeout=25))]
S = pd.DataFrame(R, columns="s sec cap name".split()).drop_duplicates("s"); S = S[(S.cap >= 3e10) & (S.sec != "") & ~S.name.str.contains("Preferred|Depositary Shares,|Notes|Warrant|Right|Unit|Debenture|%", regex=True)]
def g(s):
    for _ in range(3):
        try:
            r = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1=1672531200&period2={int(time.time())}&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=15))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
            d = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close", "volume")}, pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna(); return s, d[~d.index.duplicated(keep="last")]
        except Exception: time.sleep(1)
    return s, None
O = dict(TP(16).map(g, list(S.s))); bad = [s for s, d in O.items() if d is None or len(d) < 300]; print("받을 것", len(S), "못 받음", len(bad), bad); pd.to_pickle((S, {s: d for s, d in O.items() if s not in bad}), f"{SP}/fib/d.pkl")
