import sys, os, time, pandas as pd; sys.path.insert(0, "/home/user/quant/src"); from polygon_download import get
OUT = sys.argv[1]
while not os.path.exists("/home/user/quant/data/stock_DIA_5m.parquet"): time.sleep(5)
for t in ("QQQ", "SPY"):
    p = f"{OUT}/{t}_1m.parquet"; rows, a, END = [], pd.Timestamp("2024-12-26"), pd.Timestamp("2026-12-21")
    if os.path.exists(p): continue
    while a <= END:
        b = min(a + pd.Timedelta(days=58), END); url = f"https://api.polygon.io/v2/aggs/ticker/{t}/range/1/minute/{a:%Y-%m-%d}/{b:%Y-%m-%d}?adjusted=true&sort=asc&limit=50000"
        while url: d = get(url); rows += d.get("results", []); url = d.get("next_url"); time.sleep(12.5)
        print(t, a.date(), len(rows), flush=True); a = b + pd.Timedelta(days=1)
    df = pd.DataFrame(rows); df["ts"] = pd.to_datetime(df["t"], unit="ms", utc=True); df[["ts", "o", "h", "l", "c", "v"]].drop_duplicates("ts").set_index("ts").sort_index().to_parquet(p); print("완료", t, len(df), flush=True)
