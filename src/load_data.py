"""바이낸스 원본 zip -> parquet 변환.

- 1분봉 klines (USDT-M 무기한 선물)
- 5분 단위 미결제약정(OI) metrics
"""
import glob
import io
import os
import zipfile

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw")
OUT = os.path.join(ROOT, "data")

KCOLS = ["open_time", "open", "high", "low", "close", "volume", "close_time",
         "quote_volume", "count", "taker_buy_volume", "taker_buy_quote_volume", "ignore"]


def read_zip_csv(path, names=None):
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    first = raw.split(b"\n", 1)[0]
    has_header = not first[:1].isdigit()
    return pd.read_csv(io.BytesIO(raw), header=0 if has_header else None,
                       names=None if has_header else names)


def build_klines(sym):
    files = sorted(glob.glob(os.path.join(RAW, "klines", f"{sym}-1m-*.zip")))
    df = pd.concat([read_zip_csv(f, KCOLS) for f in files], ignore_index=True)
    df["ts"] = pd.to_datetime(df["open_time"].astype("int64"), unit="ms", utc=True)
    df = df[["ts", "open", "high", "low", "close", "volume", "quote_volume",
             "taker_buy_quote_volume"]].astype({c: "float64" for c in
             ["open", "high", "low", "close", "volume", "quote_volume", "taker_buy_quote_volume"]})
    df = df.drop_duplicates("ts").sort_values("ts").set_index("ts")
    df.to_parquet(os.path.join(OUT, f"{sym}_1m.parquet"))
    return df


def build_metrics(sym):
    files = sorted(glob.glob(os.path.join(RAW, "metrics", f"{sym}-metrics-*.zip")))
    df = pd.concat([read_zip_csv(f) for f in files], ignore_index=True)
    df["ts"] = pd.to_datetime(df["create_time"], utc=True)
    df = df[["ts", "sum_open_interest", "sum_open_interest_value"]].rename(
        columns={"sum_open_interest": "oi", "sum_open_interest_value": "oi_usd"})
    df = df.drop_duplicates("ts").sort_values("ts").set_index("ts").astype("float64")
    df.to_parquet(os.path.join(OUT, f"{sym}_oi5m.parquet"))
    return df


if __name__ == "__main__":
    import sys
    syms = sys.argv[1:] or ["BTCUSDT", "ETHUSDT"]
    for s in syms:
        k = build_klines(s)
        print(s, "klines", k.index.min(), "~", k.index.max(), len(k))
        if glob.glob(os.path.join(RAW, "metrics", f"{s}-metrics-*.zip")):
            m = build_metrics(s)
            print(s, "oi", m.index.min(), "~", m.index.max(), len(m))
