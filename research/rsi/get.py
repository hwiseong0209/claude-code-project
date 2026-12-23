import sys, json, time, urllib.request, numpy as np, pandas as pd; SP = sys.argv[1]; A = "/home/user/claude-code-project/data/stock_SOXL_1m.parquet"; d = pd.read_parquet(A); d.columns = [c[0] for c in d.columns]; out = []
for tk, a, b in (("SOXL", "2026-11-24", "2026-12-08"), ("SOXL", "2026-12-09", "2026-12-23")):
    for k in range(3):
        try: j = json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.polygon.io/v2/aggs/ticker/{tk}/range/1/minute/{a}/{b}?adjusted=true&sort=asc&limit=50000", headers={"User-Agent": "Mozilla/5.0"}), timeout=25)); break
        except Exception as e: print(str(e)[:60]); time.sleep(13); j = {}
    r = j.get("results") or []; print(a, len(r)); out += r
n = pd.DataFrame(out); n.index = pd.to_datetime(n.t, unit="ms", utc=True); n = n[["o", "h", "l", "c", "v"]]; d.index = pd.to_datetime(d.index, utc=True); z = pd.concat([d[d.index < n.index[0]], n]); z = z[~z.index.duplicated(keep="last")].sort_index(); ov = d.index.intersection(n.index); print("겹치는 분", len(ov), "종가 차이 최대", (d.c[ov] / n.c[ov] - 1).abs().max() if len(ov) else None); z.index = z.index.tz_convert("America/New_York"); z.to_pickle(f"{SP}/rsi/soxl1m.pkl"); print(z.index[0], z.index[-1], z.c.iloc[-1]); s = z["2026-11-01":]; print("11월 뒤 최저", s.l.min(), s.l.idxmin(), "한국", s.l.idxmin().tz_convert("Asia/Seoul"))
g = np.log(z.c).diff().abs(); print("한 분에 20% 넘게 튄 것", g[g > .2].index[:6].tolist())
def bars(z, full):
    b = z.resample("4h", origin="start_day").agg(dict(o="first", h="max", l="min", c="last", v="sum")); b["trd"] = b.c.notna(); wd, h = b.index.weekday, b.index.hour
    keep = b.trd & (h >= 4) & (h < 20)
    if full: keep = keep | ((h == 20) & np.isin(wd, (6, 0, 1, 2, 3))) | ((h == 0) & np.isin(wd, (0, 1, 2, 3, 4)))
    b = b[keep]; b["c"] = b.c.ffill(); return b.assign(**{q: b[q].fillna(b.c) for q in "ohl"})
def rsi(c, n=14):
    x = c.diff(); u, w = x.clip(lower=0).values, (-x).clip(lower=0).values; out = np.full(len(c), np.nan); U, W = u[1:n + 1].mean(), w[1:n + 1].mean(); out[n] = 100 * U / (U + W)
    for i in range(n + 1, len(c)): U, W = (U * (n - 1) + u[i]) / n, (W * (n - 1) + w[i]) / n; out[i] = 100 * U / (U + W) if U + W else 50
    return pd.Series(out, c.index)
for nm, full in (("하루 4봉(04~20시)", False), ("하루 6봉(주간거래 자리 포함, 거래 없으면 그대로)", True)):
    b = bars(z, full); c = b.c[:"2026-12-22 19:59"].copy(); c[pd.Timestamp("2026-12-22 20:00", tz="America/New_York")] = 36.98; r = rsi(c); m = r.rolling(9).mean(); print(nm, len(b), "지금 RSI", r.iloc[-1].round(2), "9평균", m.iloc[-1].round(2), "| 토스 41.71 / 48.03 |", r.iloc[-6:].round(1).tolist())
