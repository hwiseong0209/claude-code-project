import json, urllib.request, pandas as pd, numpy as np
def y(t, rg, iv, pp="true"):
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range={rg}&interval={iv}&includePrePost={pp}", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    return pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("Asia/Seoul")).dropna()
for t in ("SKDD", "SKHQ", "SKHZ", "SKHU", "SKHX", "SKHL", "SKUU", "SK", "SKHY", "KRWX", "EWY", "KORU"):
    try:
        d = y(t, "6mo", "1d", "false"); m = y(t, "5d", "1m"); a = m.between_time("09:00", "09:29"); n = a.groupby(a.index.date).size()
        z = a.groupby(a.index.date).apply(lambda w: f"{w.o.iloc[0]:.2f}→{w.c.iloc[-1]:.2f}").to_dict(); print(t, "상장(자료 시작)", d.index[0].date(), "가격", round(d.c.iloc[-1], 2), "하루 거래대금 $M", round((d.c * d.v).tail(20).mean() / 1e6, 1), "| 9시~9시반 거래 있던 분(30분 중)", {f"{k:%m-%d}": int(v) for k, v in n.items()}, {f"{k:%m-%d}": v for k, v in list(z.items())[-2:]})
    except Exception as e: print(t, "실패", str(e)[:60])
