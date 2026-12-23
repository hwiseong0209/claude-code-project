import sys, json, urllib.request, numpy as np, pandas as pd; SP = sys.argv[1]; Z = "Asia/Seoul"; FEE = .002; T = lambda x, h: pd.Timestamp(f"{x} {h}", tz=Z); Y = pd.read_pickle(f"{SP}/koru/y.pkl"); B = pd.read_pickle(f"{SP}/koru/KORUUSDT.pkl"); P = pd.read_pickle(f"{SP}/koru/KORU_pol1m.pkl")
def y(t):
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=730d&interval=60m", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; return pd.DataFrame({"o": q["open"], "c": q["close"]}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert(Z)).dropna()
G = {}
for n, d in (("삼", Y["005930.KS", "60m"]), ("닉", Y["000660.KS", "60m"]), ("현", y("005380.KS"))): o = d.o.groupby(d.index.date).first(); c = d.c.groupby(d.index.date).last(); G[n] = o / c.shift() - 1
G = pd.DataFrame(G).dropna(); G = G[G.abs().max(axis=1) < .31]
def g(v): v = pd.Series(v, dtype=float).dropna(); return f"{len(v)}번 {(v>0).mean():.0%} {v.mean():+.2%}" if len(v) else "0번"
def ex(W, x, a, tp, sl, end="09:30", side=1, tr=None):
    w = W[T(x, a):T(x, end)]
    if len(w) < 3 or w.index[0] > T(x, a) + pd.Timedelta(minutes=2): return np.nan
    p = pk = w.o.iloc[0]
    for o, h, l, c in w[["o", "h", "l", "c"]].values:
        lo, hi, op, cl = (l / p - 1, h / p - 1, o / p - 1, c / p - 1) if side > 0 else (1 - h / p, 1 - l / p, 1 - o / p, 1 - c / p)
        s = max(-sl, pk - tr) if tr and pk != p else -sl
        if lo <= s: return min(op, s) - FEE
        if tp and hi >= tp: return max(op, tp) - FEE
        if tr: pk = max(pk if pk != p else 0, hi)
    return cl - FEE
def px(W, x, h): w = W[T(x, h):T(x, h) + pd.Timedelta(minutes=2)]; return w.o.iloc[0] if len(w) else np.nan
sets = (("24-12~25-03 (사이클 전)", P, "2024-12-24", "2025-03-07"), ("25-11~26-03 (상승기)", P, "2025-11-03", "2026-03-06"), ("26-06~26-12 (하락기)", B, "2026-06-22", "2026-12-21")); rows = []
for n, W, a, b in sets:
    for x in G.index:
        if not (pd.Timestamp(a).date() <= x <= pd.Timestamp(b).date()): continue
        p0, p2 = px(W, x, "09:00"), px(W, x, "09:02")
        if np.isnan(p0) or np.isnan(p2): continue
        r = dict(기간=n, d=x, lo=min(G.삼[x], G.닉[x]), hi=max(G.삼[x], G.닉[x]), hy=G.현[x], k2=p2 / p0 - 1)
        for m in (3, 5, 10, 20): r[f"p{m}"] = px(W, x, f"09:{2+m:02d}") / p2 - 1
        for sd, k in ((1, "L"), (-1, "S")): r[k + "익1손1"] = ex(W, x, "09:02", .01, .01, side=sd); r[k + "익2손1.5"] = ex(W, x, "09:02", .02, .015, side=sd); r[k + "익3손2"] = ex(W, x, "09:02", .03, .02, side=sd); r[k + "9:12"] = ex(W, x, "09:02", None, .02, "09:12", sd)
        rows.append(r)
R = pd.DataFrame(rows); R.to_pickle(f"{SP}/koru/R4.pkl"); C = R[R.d >= pd.Timestamp("2025-09-01").date()]
def show(n, q, k):
    s = 1 if k == "L" else -1; print(f"  {n:26s} {len(q):3d}일 | 탄 뒤 " + " ".join(f"{m}분 {s*q[f'p{m}'].mean():+.2%}" for m in (3, 5, 10, 20)) + " | " + " | ".join(f"{e} {g(q[k+e])}" for e in ("익1손1", "익2손1.5", "익3손2", "9:12")))
for n, q in [("사이클 이후 전체", C)] + [(s[0], R[R.기간 == s[0]]) for s in sets]:
    print("==", n, len(q), "일"); show("롱 아무 날", q, "L"); show("롱 둘 다 +1%", q[q.lo >= .01], "L"); show("롱 둘 다 플러스+코루 +0.2%", q[(q.lo > 0) & (q.k2 >= .002)], "L"); show("롱 둘 다 +1%+코루 +0.2%", q[(q.lo >= .01) & (q.k2 >= .002)], "L"); show("  〃 +현대차도 플러스", q[(q.lo >= .01) & (q.k2 >= .002) & (q.hy > 0)], "L"); show("롱 둘 다 +1%인데 코루 안오름", q[(q.lo >= .01) & (q.k2 < .002)], "L"); show("숏 둘 다 -1%+코루 -0.2%", q[(q.hi <= -.01) & (q.k2 <= -.002)], "S"); show("숏 아무 날", q, "S")
z = C[(C.lo >= .01) & (C.k2 >= .002)]; r = z["L익2손1.5"].dropna(); print("t", round(r.mean() / r.std() * len(r) ** .5, 2), "연속 손실", max(len(s) for s in "".join("1" if v > 0 else "0" for v in r).split("1")), "월별", {k: (len(v), f"{v.mean():+.1%}") for k, v in r.groupby([str(x)[:7] for x in z.d[r.index]])})
