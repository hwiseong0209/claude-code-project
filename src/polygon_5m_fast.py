"""Polygon 5분봉 2년치, 두 달씩 한 번에 (무료 키 1분 5회). 저장: data/stock_<티커>_5m.parquet (UTC). 이미 있으면 건너뜀"""
import os, sys, time, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA
from polygon_download import get
A0 = pd.Timestamp("2024-12-24"); END = pd.Timestamp("2026-12-21")
for t in sys.argv[1:]:
    p = os.path.join(DATA, f"stock_{t}_5m.parquet")
    if os.path.exists(p): print("있음", t, flush=True); continue
    rows, a = [], A0
    while a <= END:
        b = min(a + pd.Timedelta(days=55), END); url = f"https://api.polygon.io/v2/aggs/ticker/{t}/range/5/minute/{a:%Y-%m-%d}/{b:%Y-%m-%d}?adjusted=true&sort=asc&limit=50000"
        while url: d = get(url); rows += d.get("results", []); url = d.get("next_url"); time.sleep(12.3)
        a = b + pd.Timedelta(days=1)
    df = pd.DataFrame(rows)
    if not len(df): print("없음", t, flush=True); continue
    df["ts"] = pd.to_datetime(df["t"], unit="ms", utc=True); df = df.rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})[["ts", "open", "high", "low", "close", "volume"]].drop_duplicates("ts").set_index("ts").sort_index(); df.to_parquet(p); print("완료", t, len(df), df.index.min(), df.index.max(), flush=True)
