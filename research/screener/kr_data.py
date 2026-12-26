"""국내 종목 목록(트레이딩뷰 업종 페이지: 코드·이름)과 일봉(야후 .KS/.KQ) 받기"""
import sys, os, re, json, glob, time, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor as X; SP = sys.argv[1]; H = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36"}; K = f"{SP}/kr"
def raw(u, n=3):
    for k in range(n):
        try: return U.urlopen(U.Request(u, headers=H), timeout=25).read()
        except U.HTTPError as e:
            if e.code == 404: return None
            err = e; time.sleep(1.5 * (k + 1))
        except Exception as e: err = e; time.sleep(1.5 * (k + 1))
    raise err
P = re.compile(r'\{"description":"([^"]*)","exchange":"KRX".{0,220}?"name":"([0-9A-Z]{6})","type":"(\w+)","typespecs":\["?(\w*)')
def lst():
    N = {}; L = [l.strip() for f in ("secs.txt", "inds.txt") for l in open(f"{K}/{f}")]
    def one(u):
        try: return P.findall(raw("https://kr.tradingview.com" + u).decode("utf8"))
        except Exception as e: print(u, repr(e)[:60]); return []
    for h in glob.glob(f"{K}/tv_*.html"): N.update({c: d for d, c, t, s in P.findall(open(h, encoding="utf8").read()) if t == "stock" and s == "common"})
    with X(6) as p:
        for r in p.map(one, L): N.update({c: d for d, c, t, s in r if t == "stock" and s == "common"})
    return {c: re.sub("보통주$", "", d) for c, d in N.items()}
def day(c):
    best = None
    for m in ("KS", "KQ"):
        try:
            b = raw(f"https://query1.finance.yahoo.com/v8/finance/chart/{c}.{m}?interval=1d&range=5y")
            if not b: continue
            j = json.loads(b)["chart"]["result"][0]; q = j["indicators"]["quote"][0]; d = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close", "volume")}, index=(pd.to_datetime(j["timestamp"], unit="s") + pd.Timedelta(hours=9)).normalize()).dropna(); d = d[~d.index.duplicated(keep="last")]
            if len(d) and (best is None or (d.index[-1], len(d)) > (best[1].index[-1], len(best[1]))): best = ({"KSE": "KS", "KOSDAQ": "KQ"}.get(j["meta"].get("fullExchangeName"), m), d)
            if best and best[1].index[-1] >= pd.Timestamp.now() - pd.Timedelta(days=6): break
        except Exception: pass
    return c, best
if __name__ == "__main__":
    t = time.time()
    if sys.argv[2] == "list": N = lst(); json.dump(N, open(f"{K}/names.json", "w"), ensure_ascii=False); print("종목", len(N), round(time.time() - t), "초")
    else:
        N = json.load(open(f"{K}/names.json")); L = sorted(N); i = int(sys.argv[3]); D = {}
        with X(6) as p:
            for c, b in p.map(day, L[i::4]):
                if b: D[c] = b
        pd.to_pickle(D, f"{K}/d{i}.pkl"); print(i, len(L[i::4]), "받음", len(D), round(time.time() - t), "초")
