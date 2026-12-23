import sys, os, pandas as pd
SP = sys.argv[1]; X = {}; R = "/home/user/quant/data/"; Y = pd.read_pickle(f"{SP}/day/bars4.pkl"); ag = {"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}
for t, f in (("SOXL", "1m"), ("MU", "1m"), ("SNDK", "1m"), ("TQQQ", "5m"), ("QQQ", "5m")) + tuple((q, "5m") for q in "NVDA AMD AVGO SMH NVDL TSM TECL USD INTC MRVL LRCX AMAT KLAC ARM QCOM ASML TSLA".split() if os.path.exists(f"{R}stock_{q}_5m.parquet")):
    d = pd.read_parquet(f"{R}stock_{t}_{f}.parquet"); d.index = d.index.tz_convert("America/New_York"); d = d.rename(columns=dict(open="o", high="h", low="l", close="c", volume="v"))[list("ohlcv")]
    d = d.resample("5min").agg(ag).dropna(subset=["o"]); hm = d.index.hour * 60 + d.index.minute; d = d[(hm >= 240) & (hm < 1200)]
    # 장 밖 엉뚱한 체결 한 틱: 몸통 밖으로 5%+ 튄 꼬리만 잘라냄 (야후 받을 때와 같은 처리)
    mx, mn = d[["o", "c"]].max(axis=1), d[["o", "c"]].min(axis=1); ext = (hm[(hm >= 240) & (hm < 1200)] < 570) | (hm[(hm >= 240) & (hm < 1200)] >= 960); a = (d.h - d.l).rolling(50, min_periods=5).median(); d["h"] = d.h.where(~ext | (d.h - mx <= 6 * a), mx); d["l"] = d.l.where(~ext | (mn - d.l <= 6 * a), mn)
    y = Y.get((t, "5m")); d = pd.concat([d, y[y.index > d.index[-1]][list("ohlcv")]]) if y is not None else d; X[(t, "5m")] = d
    hm = d.index.hour * 60 + d.index.minute; r = d[(hm >= 570) & (hm < 960)]; X[(t, "60m")] = r.resample("60min", offset="30min").agg(ag).dropna(subset=["o"]); X[(t, "60mx")] = d.resample("60min").agg(ag).dropna(subset=["o"])
    print(t, len(d), d.index[0].date(), d.index[-1], len(X[(t, "60m")]))
    if (t, "60m") in Y: j = X[(t, "60m")].join(Y[(t, "60m")], how="inner", rsuffix="y"); print("   1시간봉 야후와 차이", ((j.c / j.cy - 1).abs() > .002).mean().round(3), ((j.l / j.ly - 1).abs() > .004).mean().round(3), len(j))
pd.to_pickle(X, f"{SP}/day/bars5.pkl")
