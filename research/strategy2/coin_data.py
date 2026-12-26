"""비트마인과 이더리움 5분봉 받기(코인 따라가는 주식들 포함). 저장: SP/coin/*.pkl, 시각은 봉 시작(UTC)."""
import sys, json, io, zipfile, time, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor as X; SP = sys.argv[1]; H = {"User-Agent": "Mozilla/5.0"}
def st(a):
    s, d0 = a; out = []; u = f"https://api.polygon.io/v2/aggs/ticker/{s}/range/5/minute/{d0}/2026-12-26?adjusted=true&sort=asc&limit=50000"
    while u:
        for k in range(6):
            try: j = json.load(U.urlopen(U.Request(u, headers=H), timeout=25)); break
            except Exception as e: err = str(e)[:80]; time.sleep(13 if "429" in err else 2)
        else: return s, len(out), err
        out += j.get("results") or []; u = j.get("next_url")
    d = pd.DataFrame(out); d.index = pd.to_datetime(d.t, unit="ms"); d = d[["o", "h", "l", "c", "v"]]; d[~d.index.duplicated()].to_pickle(f"{SP}/coin/{s}.pkl"); return s, len(d), str(d.index[0]) + " ~ " + str(d.index[-1])
def cz(u):
    for k in range(3):
        try: z = zipfile.ZipFile(io.BytesIO(U.urlopen(U.Request(u, headers=H), timeout=25).read())); return pd.read_csv(z.open(z.namelist()[0]), header=None).iloc[:, :6]
        except Exception as e: time.sleep(1)
    return None
def coin(s):
    B = "https://data.binance.vision/data/spot"; us = [f"{B}/monthly/klines/{s}/5m/{s}-5m-{m}.zip" for m in pd.period_range("2024-11", "2026-11", freq="M")] + [f"{B}/daily/klines/{s}/5m/{s}-5m-{d:%Y-%m-%d}.zip" for d in pd.date_range("2026-12-01", "2026-12-25")]
    with X(8) as p: L = [x for x in p.map(cz, us) if x is not None]
    d = pd.concat(L); t = pd.to_numeric(d[0], errors="coerce"); d = d[t.notna()]; t = t.dropna().astype("int64"); t = np.where(t > 1e14, t // 1000, t); d.index = pd.to_datetime(t, unit="ms"); d = d.iloc[:, 1:].astype(float); d.columns = list("ohlcv"); d = d[~d.index.duplicated()].sort_index(); d.to_pickle(f"{SP}/coin/{s}.pkl"); return s, len(d), f"{d.index[0]} ~ {d.index[-1]} 받은 파일 {len(L)}/{len(us)}"
if len(sys.argv) > 2 and sys.argv[2] == "coin": [print(r, flush=True) for r in map(coin, ("ETHUSDT", "BTCUSDT"))]
with X(3) as p:
    for r in p.map(st, [("BMNR", "2025-06-05"), ("SBET", "2025-06-01"), ("MSTR", "2024-12-20"), ("COIN", "2024-12-20"), ("MARA", "2024-12-20"), ("RIOT", "2024-12-20")]): print(r, flush=True)
