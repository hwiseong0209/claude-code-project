import sys, io, zipfile, urllib.request, pandas as pd; from concurrent.futures import ThreadPoolExecutor; SP = sys.argv[1]; S = "SOXLUSDT"
def f(p):
    try: z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(f"https://data.binance.vision/data/futures/um/{p}", timeout=20).read())); d = pd.read_csv(z.open(z.namelist()[0]), header=None); d = d[pd.to_numeric(d[0], errors="coerce").notna()]; return d.iloc[:, :6].astype(float)
    except Exception as e: return None
P = [f"monthly/klines/{S}/15m/{S}-15m-{m:%Y-%m}.zip" for m in pd.date_range("2025-10-01", "2026-11-01", freq="MS")] + [f"daily/klines/{S}/15m/{S}-15m-{d:%Y-%m-%d}.zip" for d in pd.date_range("2026-12-01", "2026-12-21")]
with ThreadPoolExecutor(8) as ex: r = [x for x in ex.map(f, P) if x is not None]
d = pd.concat(r); d.columns = list("tohlcv"); d.index = pd.to_datetime(d.t, unit="ms", utc=True).dt.tz_convert("Asia/Seoul"); d = d[~d.index.duplicated()].sort_index().drop(columns="t"); d.to_parquet(f"{SP}/flag/SOXL_bn15.parquet"); print(len(d), d.index[0], d.index[-1], d.c.iloc[-1])
for i in range(200, len(d)):
    w = d.iloc[i-110:i+1]
    if abs(d.l.iloc[i] - 36.15) < .25 and w.h.max() > 45.8 and w.h.max() < 47 and d.l.iloc[i] == w.l.min(): print(d.index[i], d.iloc[i].round(2).tolist(), "고점", w.h.max(), w.h.idxmax()); break
print(d.c.resample("1D").last().tail(12).round(2).to_dict())
