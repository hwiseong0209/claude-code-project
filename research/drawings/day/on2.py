import pandas as pd
r = pd.read_parquet("/home/user/quant/data/stock_SOXX_5m.parquet"); k = r.tz_convert("Asia/Seoul"); e = r.index.tz_convert("America/New_York"); n = (e.hour >= 20) | (e.hour < 4); q = pd.Series(1, index=e[n]); print("밤 봉 있는 날(미국 저녁 기준)", q.groupby((q.index - pd.Timedelta(hours=4)).date).sum().to_dict())
c = r.copy(); c.index = e; print(c[n].head(3).round(2).to_string()); d = c["2026-12-07":]; print(d.groupby([d.index.date, d.index.hour]).size().unstack().to_string())
