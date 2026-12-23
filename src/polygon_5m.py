"""Polygon 미국 주식/ETF 5분봉 다운로드 (무료 키, 최근 약 2년). 저장: data/stock_<티커>_5m.parquet (UTC)"""
import os
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA  # noqa: E402
from polygon_download import get  # noqa: E402

BASE = "https://api.polygon.io/v2/aggs/ticker/{t}/range/5/minute/{a}/{b}?adjusted=true&sort=asc&limit=50000"

for t in sys.argv[1:]:
    rows = []
    for m in pd.date_range("2024-12-01", "2026-11-01", freq="MS"):
        a, b = m.strftime("%Y-%m-%d"), (m + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d")
        url = BASE.format(t=t, a=a, b=b)
        while url:
            d = get(url)
            rows += d.get("results", [])
            url = d.get("next_url")
            time.sleep(13)
    df = pd.DataFrame(rows)
    df["ts"] = pd.to_datetime(df["t"], unit="ms", utc=True)
    df = df.rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})
    df = df[["ts", "open", "high", "low", "close", "volume"]].drop_duplicates("ts").set_index("ts").sort_index()
    df.to_parquet(os.path.join(DATA, f"stock_{t}_5m.parquet"))
    print("완료", t, len(df), df.index.min(), df.index.max(), flush=True)
