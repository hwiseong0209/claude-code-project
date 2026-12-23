import sys, json, time, urllib.request, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor; SP = sys.argv[1]
U = list(pd.read_pickle(f"{SP}/pro/stk.pkl")) + ["QQQ", "SPY", "SOXX"]
def get(t):
    try: r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={int(time.time())-86400*500}&period2={int(time.time())}&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; d = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)).dropna(); return t, d[~d.index.duplicated(keep="last")]
    except Exception: return t, None
def bn(t):
    for d in ("2026-12-20", "2026-12-18"):
        try: urllib.request.urlopen(urllib.request.Request(f"https://data.binance.vision/data/futures/um/daily/klines/{t}USDT/1d/{t}USDT-1d-{d}.zip", method="HEAD"), timeout=10); return "바낸O"
        except Exception: pass
    return "바낸X"
with ThreadPoolExecutor(8) as ex: D = {t: d for t, d in ex.map(get, U) if d is not None and len(d) > 250}
print("지금(뉴욕)", pd.Timestamp.now(tz="America/New_York").strftime("%m-%d %H:%M"), "마지막 봉", D["QQQ"].index[-1].date(), "종목", len(D)); sig, wait = [], []
for t, d in D.items():
    O, H, L, C = (d[x].values for x in "ohlc"); e = {q: d.c.ewm(span=q, adjust=False).mean().values for q in (9, 21, 50)}; adr = ((d.h / d.l) - 1).rolling(20).mean().shift().values; hi = d.h.rolling(10).max().shift().values; r63 = d.c.pct_change(63).shift().values; dv = (d.c * d.v).rolling(20).mean().shift().values; n = len(C)
    if t in ("QQQ", "SPY", "SOXX"): m = d.c.rolling(20).mean(); lo = (m - 2 * d.c.rolling(20).std()).iloc[-1]; print(t, round(C[-1], 2), "200일선", round(d.c.rolling(200).mean().iloc[-1], 2), "볼린저 하단", round(lo, 2)); continue
    for i in range(n - 6, n):
        k = next((q for q in range(1, 11) if H[i-q] == hi[i]), 0); up = C[i-1] > e[50][i-1] and e[9][i-1] > e[21][i-1] > e[21][i-6] and adr[i] > .04 and dv[i] > 2e7 and r63[i] > .3
        if up and 3 <= k <= 7 and L[i] <= e[9][i-1] and L[i] >= e[21][i-1] * .98 and C[i] > O[i] and C[i] > e[9][i] and C[i] / (L[i] * .999) - 1 <= .03: sig.append((t, d.index[i].strftime("%m-%d"), "산 값", round(C[i], 2), "손절", round(L[i] * .999, 2), "지금", round(C[-1], 2)))
    k = int(np.argmax(H[-10:][::-1])); r = d.c.pct_change(63).iloc[-1]
    if C[-1] > e[50][-1] and e[9][-1] > e[21][-1] > e[21][-6] and ((d.h / d.l) - 1).tail(20).mean() > .04 and (d.c * d.v).tail(20).mean() > 2e7 and r > .3: wait.append((t, round(C[-1], 2), f"3달 {r:+.0%}", f"고점 뒤 {k}일", "9일선", round(e[9][-1], 2), "21일선", round(e[21][-1], 2), "9일선까지", f"{e[9][-1]/C[-1]-1:+.1%}"))
print("최근 6일 신호", sig)
with ThreadPoolExecutor(6) as ex: b = list(ex.map(bn, [w[0] for w in wait]))
for w, x in sorted(zip(wait, b), key=lambda z: -float(z[0][-1].rstrip('%'))): print(*w, x)
