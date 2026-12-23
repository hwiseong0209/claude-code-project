import sys, io, zipfile, urllib.request, pandas as pd; from concurrent.futures import ThreadPoolExecutor; SP = sys.argv[1]
def g(d):
    try: z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(f"https://data.binance.vision/data/futures/um/daily/klines/SOXLUSDT/1m/SOXLUSDT-1m-{d:%Y-%m-%d}.zip", timeout=20).read())); x = pd.read_csv(z.open(z.namelist()[0]), header=None, dtype=str); x = x[x[0].str.isdigit()].iloc[:, :6].astype(float); x.columns = ["t", *"ohlcv"]; return x
    except Exception as e: print(d.date(), repr(e)[:60])
with ThreadPoolExecutor(8) as p: L = [x for x in p.map(g, pd.date_range("2026-11-22", "2026-12-22")) if x is not None]
q = pd.concat(L); q.index = pd.to_datetime(q.t.astype("int64"), unit="ms", utc=True).dt.tz_convert("America/New_York"); a = pd.read_parquet("/home/user/claude-code-project/data/SOXLUSDT_1m.parquet"); a.columns = [x[0] if x in ("open", "high", "low", "close", "volume") else x for x in a.columns]; a.index = a.index.tz_convert("America/New_York"); q = pd.concat([a[list("ohlcv")].astype(float), q[list("ohlcv")]]); q = q[~q.index.duplicated(keep="last")].sort_index(); q.to_pickle(f"{SP}/v2/perp.pkl"); print(q.index[0], q.index[-1], len(q))
