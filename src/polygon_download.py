"""Polygon 미국 주식 1분봉 다운로드 (무료 키: 1분에 5회, 최근 약 2년).

키는 작업 환경의 네트워크 프록시가 자동으로 붙여준다(코드에 키 없음).
저장: data/stock_<티커>_1m.parquet  (시간: UTC, 정규장 외 시간 포함)
"""
import json
import os
import sys
import time
import urllib.request

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA  # noqa: E402

BASE = "https://api.polygon.io/v2/aggs/ticker/{t}/range/1/minute/{a}/{b}?adjusted=true&sort=asc&limit=50000"


def get(url):
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url), timeout=60) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            print("  재시도", attempt + 1, repr(e)[:120], flush=True)
            time.sleep(20)
    return {}


def download(ticker, start, end):
    rows = []
    months = pd.date_range(start, end, freq="MS")
    for m in months:
        a, b = m.strftime("%Y-%m-%d"), (m + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d")
        url = BASE.format(t=ticker, a=a, b=b)
        while url:
            d = get(url)
            rows += d.get("results", [])
            url = d.get("next_url")
            time.sleep(13)  # 무료: 1분 5회
        print(ticker, a, "누적", len(rows), flush=True)
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["ts"] = pd.to_datetime(df["t"], unit="ms", utc=True)
    df = df.rename(columns={"o": "open", "h": "high", "l": "low", "c": "close", "v": "volume"})
    df = df[["ts", "open", "high", "low", "close", "volume"]].drop_duplicates("ts").set_index("ts").sort_index()
    df.to_parquet(os.path.join(DATA, f"stock_{ticker}_1m.parquet"))
    return df


if __name__ == "__main__":
    for t, start in [("SOXL", "2024-12-01"), ("MU", "2024-12-01"), ("SNDK", "2025-02-01")]:
        d = download(t, start, "2026-11-01")
        print("완료", t, len(d), d.index.min() if len(d) else None, d.index.max() if len(d) else None, flush=True)
