import sys, io, zipfile, urllib.request, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor; SP = sys.argv[1]; sys.path[:0] = [f"{SP}/rsi", f"{SP}/sig"]; from rsi_bt import bars, rsi; from ref import day; NY = "America/New_York"
def one(d):
    r = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(f"https://data.binance.vision/data/futures/um/daily/klines/SOXLUSDT/1m/SOXLUSDT-1m-{d:%Y-%m-%d}.zip", timeout=20).read())); x = pd.read_csv(r.open(r.namelist()[0]), header=None, low_memory=False); x = x[pd.to_numeric(x[0], errors="coerce").notna()].astype(float); return pd.DataFrame(dict(o=x[1].values, h=x[2].values, l=x[3].values, c=x[4].values, v=x[5].values), index=pd.to_datetime(x[0].values, unit="ms", utc=True))
a = pd.read_parquet("/home/user/claude-code-project/data/SOXLUSDT_1m.parquet")[["open", "high", "low", "close", "volume"]]; a.columns = list("ohlcv")
with ThreadPoolExecutor(8) as ex: n = list(ex.map(one, pd.date_range("2026-11-23", "2026-12-21")))
p = pd.concat([a] + n); p = p[~p.index.duplicated()].sort_index().tz_convert(NY); p.to_pickle(f"{SP}/sig/perp.pkl"); z = pd.read_pickle(f"{SP}/rsi/soxl1m.pkl"); d = day(z)
def mix(adj, src=p):
    wd, h = src.index.weekday, src.index.hour; on = src[((h >= 20) & np.isin(wd, (6, 0, 1, 2, 3))) | ((h < 4) & (wd < 5))][list("ohlcv")].copy()
    if adj:
        s = d.c.reindex(src.index).dropna(); r = (s / src.c.reindex(s.index)); e = r.groupby(r.index.date).last(); e.index = pd.to_datetime(e.index); g = (on.index.tz_localize(None) + pd.Timedelta(hours=4)).normalize(); k = e.reindex(pd.date_range(e.index[0], g.max())).ffill().shift(1); f = k.reindex(g).values; on = on.assign(**{q: on[q] * f for q in "ohlc"}).dropna(subset=["c"])
    return pd.concat([d[list("ohlcv")], on]).sort_index()
T = bars(z, 4); T["r"] = rsi(T.c); O = bars(d, 4); O["r"] = rsi(O.c); k = T.index[(T.index >= "2026-12-06 20:00") & (T.index <= "2026-12-21 16:00")]; nt = np.isin(k.hour, (20, 0))
for nm, x in (("바이낸스 그대로", mix(0)), ("바이낸스 + 비율 맞춤", mix(1)), ("낮만(지금 봇)", None)):
    B = O if x is None else bars(x, 4); r = rsi(B.c).reindex(k); e = (r - T.r[k]).abs(); c = (B.c.reindex(k) / T.c[k] - 1).abs(); print(f"{nm:14s} RSI 차이 낮 봉: 중앙 {e[~nt].median():.2f} 최대 {e[~nt].max():.2f} | 밤 봉: 중앙 {e[nt].median():.2f} 최대 {e[nt].max():.2f} | 밤 종가 차이 중앙 {c[nt].median():.2%} 최대 {c[nt].max():.2%}")
mix(1).to_pickle(f"{SP}/sig/mix.pkl"); print("자료", p.index[0], p.index[-1])
