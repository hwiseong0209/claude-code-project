import sys, json, urllib.request, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, "/home/user/quant/src"); from polygon_download import get
rows = []
for x in ("nasdaq", "nyse", "amex"):
    try: r = json.load(urllib.request.urlopen(f"https://raw.githubusercontent.com/rreichel3/US-Stock-Symbols/main/{x}/{x}_full_tickers.json", timeout=20)); rows += [dict(t=q["symbol"].strip(), name=q["name"], cap=float(q["marketCap"] or 0), ind=q.get("industry"), sec=q.get("sector")) for q in r]; print(x, len(r))
    except Exception as e: print(x, str(e)[:80])
g = pd.DataFrame(get("https://api.polygon.io/v2/aggs/grouped/locale/us/market/stocks/2026-12-21?adjusted=true").get("results", [])); g["dv"] = g.c * g.v; print("전체", len(g), "거래대금 2천만 달러 이상", (g.dv > 1.2e7).sum())
u = pd.DataFrame(rows); bad = "Warrant|Right|Unit|Preferred|Depositary Shares, |Notes|ETF|Fund|Trust, "
m = g[["T", "c", "dv"]].merge(u, left_on="T", right_on="t", how="left") if len(u) else g; k = m[(m.dv > 1.2e7) & (m.c > 3) & m.name.notna() & ~m.name.fillna("").str.contains(bad)]; print("보통주", len(k), "이름 없음(ETF 등)", m[(m.dv > 1.2e7) & m.name.isna()].shape[0], m[(m.dv > 3e8) & m.name.isna()]["T"].tolist()[:60]); k.to_pickle(f"{SP}/all/uni.pkl")
