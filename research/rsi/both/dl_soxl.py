import json, sys, time, urllib.request as U, urllib.error, pandas as pd; SP = sys.argv[1]
def get(u):
    for i in range(12):
        try: r = json.load(U.urlopen(U.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40)); time.sleep(12.3); return r
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
            time.sleep(13)
        except Exception: time.sleep(5)
def pull(t, n, sp, a, b):
    u = f"https://api.polygon.io/v2/aggs/ticker/{t}/range/{n}/{sp}/{a}/{b}?adjusted=true&sort=asc&limit=50000"; o = []; c = 0
    while u: j = get(u); o += j.get("results") or []; u = j.get("next_url"); c += 1
    d = pd.DataFrame(o); d.index = pd.to_datetime(d.t, unit="ms", utc=True).dt.tz_convert("America/New_York"); d = d[~d.index.duplicated()].sort_index()[list("ohlcv")]; return d, c
d, c = pull("SOXL", 1, "hour", "2024-12-26", "2026-12-24"); print("시간봉 시험", c, len(d), d.index[0], d.index[-1], flush=True); d.to_pickle(f"{SP}/x/SOXL_1h.pkl")
P = []; a = pd.Timestamp("2024-12-24")
while a <= pd.Timestamp("2026-12-24"):
    b = min(a + pd.Timedelta(days=55), pd.Timestamp("2026-12-24")); z, c = pull("SOXL", 1, "minute", f"{a:%Y-%m-%d}", f"{b:%Y-%m-%d}"); P.append(z); print(a.date(), c, len(z), flush=True); a = b + pd.Timedelta(days=1)
z = pd.concat(P); z = z[~z.index.duplicated()].sort_index(); z.to_pickle(f"{SP}/x/soxl1m.pkl"); print("SOXL 끝", len(z), z.index[0], z.index[-1], flush=True)
