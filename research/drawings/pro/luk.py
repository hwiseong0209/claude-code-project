import sys, json, time, os, urllib.request, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor; SP = sys.argv[1]; P = f"{SP}/pro/stk.pkl"
U = "NVDA AMD MU INTC AVGO QCOM MRVL LRCX KLAC AMAT ON MCHP TXN TSLA NFLX AMZN META GOOGL AAPL MSFT PLTR SNDK ARM SMCI CRDO ALAB APP HOOD COIN MSTR SOFI AFRM UPST CVNA SHOP SQ ROKU SNAP PINS UBER LYFT DASH ABNB RBLX U NET DDOG CRWD ZS OKTA SNOW MDB TWLO DOCU ZM PTON BYND TDOC FSLR ENPH SEDG RUN PLUG FCEL BLDP NIO XPEV LI RIVN LCID GME AMC BB NOK MRNA BNTX NVAX VRTX REGN GILD BIIB ILMN CELH DECK LULU CROX ELF ANF GPS M KSS F GM X CLF AA FCX NEM VALE RIO CCJ LEU SMR OKLO IONQ RGTI QBTS RKLB ASTS LUNR ACHR JOBY CAR HTZ UAL DAL CCL RCL NCLH BA GE CAT DE URI ETN VRT CEG VST NRG DVN OXY MRO APA RIG VLO CIEN LITE COHR GLW JNPR CSCO ORCL IBM CRM ADBE NOW WDC STX HPQ DELL BBY EBAY YELP W CHWY ETSY".split()
def get(t):
    try: r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=900000000&period2={int(time.time())}&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; d = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)).dropna(); return t, d[~d.index.duplicated(keep="last")]
    except Exception as e: return t, None
if not os.path.exists(P):
    with ThreadPoolExecutor(6) as ex: D = {t: d for t, d in ex.map(get, U) if d is not None and len(d) > 300}
    pd.to_pickle(D, P)
D = pd.read_pickle(P); out = []; base = []; rng = np.random.default_rng(1)
def run(O, H, L, C, e9, i, px, st, fee=.002):
    """i일에 px로 사서 손절 st, 종가가 9EMA 아래면 매도"""
    n = len(C)
    if C[i] < st: return st / px - 1 - fee, 0
    for j in range(i + 1, min(n, i + 120)):
        if L[j] <= st: return min(O[j], st) / px - 1 - fee, j - i
        if C[j] < e9[j]: return C[j] / px - 1 - fee, j - i
    return C[min(n, i + 120) - 1] / px - 1 - fee, 120
for t, d in D.items():
    O, H, L, C = (d[k].values.astype(float) for k in "ohlc"); e = {k: d.c.ewm(span=k, adjust=False).mean().values for k in (9, 21, 50)}; adr = ((d.h / d.l) - 1).rolling(20).mean().shift().values; hi = d.h.rolling(10).max().shift().values; r63 = d.c.pct_change(63).shift().values; dv = (d.c * d.v).rolling(20).mean().shift().values; n = len(C); busy = -1
    for i in range(70, n - 1):
        ok = C[i-1] > e[50][i-1] and e[9][i-1] > e[21][i-1] > e[21][i-6] and adr[i] > .04 and dv[i] > 2e7 and d.index[i] >= pd.Timestamp("2000")
        if not ok: continue
        k = next((q for q in range(1, 11) if H[i-q] == hi[i]), 0); strong = r63[i] > .3
        # 전날까지 3~7일 눌림, 오늘 저가가 9~21EMA 사이에 닿고 양봉 회복 → 종가 매수, 손절 그날 저점(3% 넘으면 안 삼)
        sig = 3 <= k <= 7 and strong and L[i] <= e[9][i-1] and L[i] >= e[21][i-1] * .98 and C[i] > O[i] and C[i] > e[9][i]
        px, st = C[i], L[i] * .999; risk = px / st - 1
        if sig and risk <= .03 and i > busy: r, m = run(O, H, L, C, e[9], i, px, st); out.append((t, d.index[i], r, m, risk)); busy = i + m
        elif strong and C[i] > e[9][i] and rng.random() < .15: st = C[i] * .975; r, m = run(O, H, L, C, e[9], i, C[i], st); base.append((t, d.index[i], r, m, .025))
A, B = (pd.DataFrame(z, columns=["t", "d", "r", "m", "risk"]) for z in (out, base)); g = lambda a: f"{len(a)}번 {(a.r>0).mean():.0%} 손익비 {a.r[a.r>0].mean()/-a.r[a.r<=0].mean():.2f} 평균 {a.r.mean()*100:+.2f}% (이길때 {a.r[a.r>0].mean()*100:+.1f} 질때 {a.r[a.r<=0].mean()*100:+.1f})" if len(a) > 10 else f"{len(a)}번"
print("종목", len(D)); print("룩 방식 전체", g(A), f"보유 {A.m.mean():.1f}일"); 
for u, v in (("2000", "2013"), ("2013", "2024-12-22"), ("2024-12-22", "2030")): print("  ", u, g(A[(A.d >= u) & (A.d < v)]), "| 아무 날", g(B[(B.d >= u) & (B.d < v)]))
print("큰 판 10개 빼면", round(A.r.sort_values()[:-10].mean() * 100, 2)); y = A.groupby("d").r.mean(); print("날짜로 묶은 t", round(y.mean() / (y.std() / np.sqrt(len(y))), 1))
