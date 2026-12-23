import sys, json, urllib.request, os, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor
SP = sys.argv[1]; Y = pd.read_pickle(f"{SP}/koru/y.pkl"); K, S, H = (pd.read_pickle(f"{SP}/koru/{s}.pkl") for s in ("KORUUSDT", "SAMSUNGUSDT", "SKHYNIXUSDT")); FEE = .002; Z = "Asia/Seoul"
T = "005930 000660 373220 207940 005380 000270 068270 105560 055550 012450 329180 034020 012330 035420 086790 009540 042660 028260 015760 316140 138040 010130 064350 011200 402340 032830 051910 005490 006400 035720".split()
def y(t):
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}.KS?range=60d&interval=5m", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; return t, pd.DataFrame({"o": q["open"], "c": q["close"]}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert(Z)).dropna()
    except Exception as e: return t, None
with ThreadPoolExecutor(8) as ex: D = {t: d for t, d in ex.map(y, T) if d is not None}
print("코스피 종목", len(D)); pd.to_pickle(D, f"{SP}/koru/kospi30.pkl")
yk = Y["KORU", "5m"]; yk1 = yk[["o", "h", "l", "c"]]
def ex(W, x, a, tp, sl, end):
    w = W[pd.Timestamp(f"{x} {a}", tz=Z):pd.Timestamp(f"{x} {end}", tz=Z)]
    if len(w) < 4: return np.nan
    P = w.o.iloc[0]
    for o, h, l, c in w[["o", "h", "l", "c"]].values:
        if l <= P * (1 - sl): return min(o, P * (1 - sl)) / P - 1 - FEE
        if h >= P * (1 + tp): return max(o, P * (1 + tp)) / P - 1 - FEE
    return w.c.iloc[-1] / P - 1 - FEE
def g(v): v = pd.Series(v).dropna(); return f"{len(v):3d}번 승 {(v>0).mean():.0%} 평균 {v.mean():+.2%}" if len(v) else "0번"
rs = []
for x in sorted({i for i in D["005930"].index.date}):
    b = {}
    for t, d in D.items():
        q = d.loc[str(x)].between_time("09:00", "09:09")
        if len(q) >= 2: b[t] = (q.c.iloc[0] / q.o.iloc[0] - 1, q.c.iloc[1] / q.o.iloc[0] - 1)
    if len(b) < 20: continue
    W = K if x < pd.Timestamp("2026-12-22").date() else yk1
    for m, a in ((0, "09:05"), (1, "09:10")):
        v = pd.Series({t: z[m] for t, z in b.items()}); w = W[pd.Timestamp(f"{x} 09:00", tz=Z):]; p0 = w.o.iloc[0] if len(w) else np.nan; w2 = W[pd.Timestamp(f"{x} {a}", tz=Z):pd.Timestamp(f"{x} 09:30", tz=Z)]
        if len(w2) < 3: continue
        rs.append(dict(d=x, a=a, br=(v > 0).mean(), two=min(v.get("005930", np.nan), v.get("000660", np.nan)), m=v.mean(), already=w2.o.iloc[0] / p0 - 1, f30=w2.o.iloc[-1] / w2.o.iloc[0] - 1, mx=w2.h.max() / w2.o.iloc[0] - 1, mn=w2.l.min() / w2.o.iloc[0] - 1, **{f"x{tp}_{sl}": ex(W, x, a, tp, sl, "09:30") for tp in (.01, .02, .03) for sl in (.015, .02)}))
R = pd.DataFrame(rs)
for a in ("09:05", "09:10"):
    for n, q in (("아무 날", R[R.a == a]), ("일제히(80%+삼전닉스)", R[(R.a == a) & (R.br >= .8) & (R.two > 0)]), ("일제히+평균 0.5%", R[(R.a == a) & (R.br >= .8) & (R.two > 0) & (R.m > .005)]), ("반대: 20% 이하", R[(R.a == a) & (R.br <= .2)])):
        if len(q): print(a, n, len(q), f"일 | 코루 이미 {q.already.mean():+.2%} | 9:30까지 {q.f30.mean():+.2%} 오름 {(q.f30>0).mean():.0%} | 중간에 최고 {q.mx.median():+.1%} 최저 {q.mn.median():+.1%} | 익1손1.5 {g(q['x0.01_0.015'])} | 익2손2 {g(q['x0.02_0.02'])} | 익3손2 {g(q['x0.03_0.02'])}")
q = R[(R.a == "09:05") & (R.br >= .8) & (R.two > 0)]; print(q[["d", "br", "m", "already", "f30", "mx", "mn", "x0.02_0.02"]].round(3).to_string(index=False))
print("\n빠르게(1분 단위, 6개월)"); days = [x for x in sorted(set(Y["005930.KS", "60m"].index.date)) if x >= K.index[0].date()]
for m in (1, 2, 3):
    A, BB, F, al = [], [], [], []
    for x in days:
        t0, t1 = (pd.Timestamp(f"{x} {h}", tz=Z) for h in ("09:00", f"09:{m:02d}"))
        if not all(t in z.index for z in (S, H, K) for t in (t0, t1)): continue
        r = ex(K, x, f"09:{m:02d}", .02, .02, "09:30"); BB.append(r)
        if min(S.o[t1] / S.o[t0], H.o[t1] / H.o[t0]) - 1 >= .003: A.append(r); al.append(K.o[t1] / K.o[t0] - 1); F.append(K.o.get(pd.Timestamp(f"{x} 09:30", tz=Z), np.nan) / K.o[t1] - 1)
    print(f"9:{m:02d} 둘 다 +0.3%: 코루 이미 {np.mean(al):+.2%} | 9:30까지 {np.nanmean(F):+.2%} 오름 {(np.array(F)>0).mean():.0%} | 익2손2 {g(A)} || 아무 날 {g(BB)}")
p = "/home/user/quant/data/stock_KORU_5m.parquet"
if os.path.exists(p):
    P = pd.read_parquet(p); P.index = P.index.tz_convert(Z); P.columns = [c[0] for c in P.columns]; n = {}
    for x in sorted(set(P.between_time("09:00", "09:04").index.date)):
        w = P[pd.Timestamp(f"{x} 09:00", tz=Z):pd.Timestamp(f"{x} 09:55", tz=Z)]
        if len(w) < 8: continue
        f1 = w.c.iloc[0] / w.o.iloc[0] - 1; r = ex(P, x, "09:05", .02, .02, "09:30"); 
        for th in (-9, .005, .01): 
            if f1 >= th: n.setdefault(th, []).append((x, r, w.c.iloc[5] / w.o.iloc[1] - 1 if len(w) > 5 else np.nan))
    print("\n폴리곤 코루 실제 거래(겨울)", {k: (g([z[1] for z in v]), f"9:30까지 {np.nanmean([z[2] for z in v]):+.2%}", str(v[0][0])) for k, v in n.items()})
