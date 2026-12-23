import sys, json, time, urllib.request, pandas as pd; SP = sys.argv[1]
def get(t):
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=800000000&period2={int(time.time())}&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; d = pd.DataFrame(dict(o=q["open"], h=q["high"], l=q["low"], c=q["close"]), index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)).dropna(); return d[~d.index.duplicated(keep="last")]
E = pd.read_pickle(f"{SP}/day/etf15.pkl"); [E.__setitem__(k, get(k)) for k in "XBI IBB KRE XRT XHB OIH IYR IYT VUG VTV SMH".split()]; pd.to_pickle(E, f"{SP}/pf/dev.pkl")
N = {}
for k in "IGV XME ITA KBE VGT IJR IWF RSP VNQ IHI SOXQ FDN XOP PPH".split():
    try: N[k] = get(k)
    except Exception as e: print(k, e)
pd.to_pickle(N, f"{SP}/pf/new.pkl"); print(len(E) - 1, {k: v.index[0].year for k, v in N.items()})
