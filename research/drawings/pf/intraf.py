import sys, os, numpy as np, pandas as pd; from multiprocessing import Pool; SP, iv, grp = sys.argv[1], sys.argv[2], sys.argv[3]; sys.path.insert(0, f"{SP}/pf"); import eng
DEV = "SOXX SMH QQQ XLK LRCX AMAT KLAC ARM QCOM ASML TSLA NVDA AMD AVGO TSM INTC MRVL MU SNDK".split(); NEW = "SPY AAPL MSFT META AMZN GOOGL PLTR NFLX IWM DIA".split(); X3 = {"SOXX", "QQQ", "XLK", "SPY", "SMH"}; CUT = "2025-12-23"
def load(t):
    f = next(f for f in ("1m", "5m") if os.path.exists(f"/home/user/quant/data/stock_{t}_{f}.parquet")); d = pd.read_parquet(f"/home/user/quant/data/stock_{t}_{f}.parquet"); d.index = d.index.tz_convert("America/New_York"); d.columns = list("ohlcv"); hm = d.index.hour * 60 + d.index.minute; d = d[(hm >= 570) & (hm < 960)]; return d.resample("5min").agg(dict(o="first", h="max", l="min", c="last", v="sum")).dropna(subset=["o"])
def rs(d, iv): return d if iv == "5min" else d.resample(iv, offset="30min").agg(dict(o="first", h="max", l="min", c="last", v="sum")).dropna(subset=["o"])
def one(a):
    t, sd = a; D = rs(load(t), iv)[list("ohlc")].astype(float); D = eng.flip(D) if sd == "숏" else D; nm, M, atr, m5 = eng.feats(D); X = eng.outcomes(D, atr, m5, float(os.environ["FEE"])); d = D.index; per = [("2024", CUT), (CUT, "2030")]; return sd, nm, np.stack([eng.stat(M[:, (d >= p) & (d < q)], X[:, (d >= p) & (d < q)]) for p, q in per])
if __name__ == "__main__":
    R = {}; T = DEV if grp == "dev" else NEW
    with Pool(4) as p:
        for sd, nm, s in p.imap_unordered(one, [(t, s) for t in T for s in ("롱", "숏")]): R[sd] = R.get(sd, 0) + s
    pd.to_pickle((nm, eng.CFG, R), f"{SP}/pf/{grp}_{iv}_{os.environ["TAG"]}.pkl")
