import sys, io, re, zipfile, urllib.request, pandas as pd, numpy as np; from concurrent.futures import ThreadPoolExecutor
SP = sys.argv[1]; B = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
def ls(p):
    o, mk = [], ""
    while True:
        x = urllib.request.urlopen(f"{B}?delimiter=/&prefix={p}&marker={mk}", timeout=20).read().decode(); k = re.findall(r"<Key>([^<]+\.zip)</Key>", x); o += k
        if "<IsTruncated>true" not in x or not k: return o
        mk = k[-1]
def rd(k):
    try:
        z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(f"https://data.binance.vision/{k}", timeout=30).read())); d = pd.read_csv(z.open(z.namelist()[0]), header=None); d = d[pd.to_numeric(d[0], errors="coerce").notna()].astype(float); return d[[0, 1, 2, 3, 4, 7]]
    except Exception as e: print(k, e); return None
for s in ("KORUUSDT", "SAMSUNGUSDT", "SKHYNIXUSDT"):
    k = ls(f"data/futures/um/daily/klines/{s}/1m/")
    with ThreadPoolExecutor(16) as ex: L = [x for x in ex.map(rd, k) if x is not None]
    d = pd.concat(L); d.columns = list("tohlc") + ["q"]; d.index = pd.to_datetime(d.t, unit="ms", utc=True).dt.tz_convert("Asia/Seoul"); d = d.sort_index()[~d.index.duplicated()]; d.drop(columns="t").to_pickle(f"{SP}/koru/{s}.pkl"); m = d.between_time("09:00", "09:29"); print(s, len(k), d.index[0], d.index[-1], "9시~9시반 분당 거래대금 중간값 $", round(m.q.median()))
