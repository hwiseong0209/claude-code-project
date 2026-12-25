import io, sys, zipfile, time, urllib.request as U, pandas as pd; from concurrent.futures import ThreadPoolExecutor; SP = sys.argv[1]
def f(d):
    for i in range(3):
        try: z = zipfile.ZipFile(io.BytesIO(U.urlopen(f"https://data.binance.vision/data/futures/um/daily/klines/SOXLUSDT/1m/SOXLUSDT-1m-{d:%Y-%m-%d}.zip", timeout=25).read())); return pd.read_csv(z.open(z.namelist()[0]), header=None, dtype=str)
        except Exception as e: err = e; time.sleep(1)
    print(d.date(), repr(err)[:60]); return None
D = pd.date_range("2026-05-15", "2026-12-24")
with ThreadPoolExecutor(16) as e: k = pd.concat([x for x in e.map(f, D) if x is not None])
k = k[k[0].str.isdigit()].iloc[:, :6].astype(float); k.columns = list("tohlcv"); k.index = pd.to_datetime(k.t, unit="ms", utc=True).dt.tz_convert("America/New_York"); k = k[~k.index.duplicated()].sort_index()[list("ohlcv")]; k.to_pickle(f"{SP}/x/perp.pkl"); print("바이낸스 끝", len(k), k.index[0], k.index[-1])
