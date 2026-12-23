import sys, json, time, os, urllib.request, numpy as np, pandas as pd; from multiprocessing import Pool; SP = sys.argv[1]; D = pd.read_pickle(f"{SP}/pro/stk.pkl"); PE = f"{SP}/pro/lev.pkl"
def get(t): r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=900000000&period2={int(time.time())}&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; d = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)).dropna(); return d[~d.index.duplicated(keep="last")]
if not os.path.exists(PE):
    L = {}
    for t in "SOXL TQQQ TECL UPRO TNA UDOW FAS LABU NAIL CURE DPST DRN DUSL WANT UTSL TPOR FNGU ERX NUGT YINN USD ROM QLD NVDL TSLL".split():
        try: L[t] = get(t)
        except Exception: pass
    pd.to_pickle(L, PE)
LEV = pd.read_pickle(PE)
B0 = dict(adr=.04, mom=.3, lo=3, hi=7, cap=.03, ex=9, half=False, slip=0., dv=2e7, rand=False)
def one(a):
    t, d, k = a; O, H, L, C = (d[x].values.astype(float) for x in "ohlc"); e = {q: d.c.ewm(span=q, adjust=False).mean().values for q in (9, 21, 50)}; adr = ((d.h / d.l) - 1).rolling(20).mean().shift().values; hi = d.h.rolling(10).max().shift().values; r63 = d.c.pct_change(63).shift().values; dv = (d.c * d.v).rolling(20).mean().shift().values; n = len(C); busy = -1; X = e[k["ex"]]; out = []; rng = np.random.default_rng(abs(hash(t)) % 9999)
    up = np.zeros(n, bool); up[70:] = (C[69:-1] > e[50][69:-1]) & (e[9][69:-1] > e[21][69:-1]) & (e[21][69:-1] > e[21][64:-6]); ok = up & (adr > k["adr"]) & (dv > k["dv"]) & (r63 > k["mom"]) & (d.index >= "2000")
    for i in np.flatnonzero(ok[:-1]):
        if i <= busy: continue
        if k["rand"]:
            if not (C[i] > e[9][i] and rng.random() < .1): continue
            st = C[i] * .977
        else:
            q = next((q for q in range(1, 11) if H[i-q] == hi[i]), 0); st = L[i] * .999
            if not (k["lo"] <= q <= k["hi"] and L[i] <= e[9][i-1] and L[i] >= e[21][i-1] * .98 and C[i] > O[i] and C[i] > e[9][i] and C[i] / st - 1 <= k["cap"]): continue
        px = C[i]; R = px - st; got = 0.; w = 1.; r = None
        for j in range(i + 1, min(n, i + 120)):
            if L[j] <= st: r = got + w * (min(O[j], st) * (1 - k["slip"]) / px - 1); break
            if k["half"] and w == 1 and H[j] >= px + 3 * R: got, w = .5 * (max(O[j], px + 3 * R) / px - 1), .5
            if C[j] < X[j]: r = got + w * (C[j] / px - 1); break
        if r is None: j = min(n, i + 120) - 1; r = got + w * (C[j] / px - 1)
        out.append((t, d.index[i], r - .002, j - i, R / px)); busy = j
    return out
def g(a): return f"{len(a):4d}번 {(a.r>0).mean():3.0%} {a.r[a.r>0].mean()/-a.r[a.r<=0].mean():.1f}:1 {a.r.mean()*100:+.2f}%" if len(a) > 10 else f"{len(a)}번"
if __name__ == "__main__":
    V = {"기본": {}, "하루폭 3%": dict(adr=.03), "하루폭 5%": dict(adr=.05), "3달 +20%": dict(mom=.2), "3달 +50%": dict(mom=.5), "눌림 2~10일": dict(lo=2, hi=10), "손절 한도 5%": dict(cap=.05), "21EMA 매도": dict(ex=21), "3배에서 절반 익절": dict(half=True), "손절 밀림 0.3%": dict(slip=.003), "아무 날(같은 조건)": dict(rand=True)}
    with Pool(3) as p:
        for nm, U, b in (("주식 150개", D, {}), ("3배·2배 ETF", LEV, dict(mom=.2, dv=5e6))):
            print("##", nm, len(U))
            for l, v in V.items():
                k = {**B0, **b, **v}; a = pd.DataFrame(sum(p.map(one, [(t, d, k) for t, d in U.items()], chunksize=8), []), columns=["t", "d", "r", "m", "risk"]); print(f"{l:14s}", g(a), "| 00~12", g(a[a.d < "2013"]), "| 13~24", g(a[(a.d >= "2013") & (a.d < "2024-12-22")]), "| 최근2년", g(a[a.d >= "2024-12-22"]))
                if l == "기본" and U is LEV: print("     종목별", {t: g(z) for t, z in a.groupby("t") if t in ("SOXL", "TQQQ", "TECL", "NVDL", "LABU", "TNA")})
                if l == "기본": a.to_pickle(f"{SP}/pro/luk_{'stk' if U is D else 'lev'}.pkl")
