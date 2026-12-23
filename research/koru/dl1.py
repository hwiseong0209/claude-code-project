import sys, time, pandas as pd; sys.path.insert(0, "/home/user/quant/src"); from polygon_download import get
rows = []
for a, b in (("2024-12-24", "2025-01-31"), ("2025-02-01", "2025-03-07"), ("2025-11-03", "2025-12-12"), ("2025-12-13", "2026-01-23"), ("2026-01-24", "2026-03-06")):
    u = f"https://api.polygon.io/v2/aggs/ticker/KORU/range/1/minute/{a}/{b}?adjusted=true&sort=asc&limit=50000"
    while u: d = get(u); rows += d.get("results", []); u = d.get("next_url"); time.sleep(12.5)
d = pd.DataFrame(rows); d.index = pd.to_datetime(d.t, unit="ms", utc=True).dt.tz_convert("Asia/Seoul"); d[["o", "h", "l", "c", "v"]].to_pickle(f"{sys.argv[1]}/koru/KORU_pol1m.pkl"); print("완료", len(d), d.index[0], d.index[-1], "9시대 분봉", len(d.between_time("09:00", "09:29")))
