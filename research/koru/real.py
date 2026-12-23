import sys, json, time, urllib.request, pandas as pd; SP = sys.argv[1]; out = []
for a, b in (("2026-09-08", "2026-09-11"), ("2026-10-26", "2026-11-27"), ("2026-11-28", "2026-12-23")):
    u = f"https://api.polygon.io/v2/aggs/ticker/KORU/range/1/minute/{a}/{b}?adjusted=false&sort=asc&limit=50000"
    for k in range(3):
        try: j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20)); break
        except Exception as e: print(a, str(e)[:80]); time.sleep(13); j = {}
    r = j.get("results") or []; print(a, b, j.get("status"), len(r), "다음 있음" if j.get("next_url") else ""); out += r
d = pd.DataFrame(out); d.index = pd.to_datetime(d.t, unit="ms", utc=True).dt.tz_convert("Asia/Seoul"); d = d[~d.index.duplicated()]; d.to_pickle(f"{SP}/koru/KORU_real_1m.pkl"); print(d.index[0], d.index[-1])
m = d.between_time("08:30", "10:30"); n = m.groupby([m.index.date, m.index.hour]).agg(분=("v", "size"), 거래량=("v", "sum")).unstack(); print(n.to_string())
