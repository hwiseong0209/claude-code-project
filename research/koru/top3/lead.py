import sys, json, urllib.request, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor as P; SP = sys.argv[1]; N, _ = pd.read_pickle(f"{SP}/koru/top3/data.pkl"); N = dict(N) | {"323410.KS": "카카오뱅크", "377300.KS": "카카오페이", "001570.KS": "금양", "066970.KS": "엘앤에프", "022100.KS": "포스코DX", "302440.KS": "SK바사", "036570.KS": "엔씨", "090430.KS": "아모레", "003490.KS": "대한항공", "069500.KS": "KODEX200", "EWY": "EWY"}
def get(t):
    for h in ("query1", "query2"):
        try: r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://{h}.finance.yahoo.com/v8/finance/chart/{t}?interval=1d&range=6y", headers={"User-Agent": "Mozilla/5.0"}), timeout=15))["chart"]["result"][0]; z = r["indicators"]["quote"][0]; return t, pd.DataFrame({k[0]: z[k] for k in ("open", "close", "volume")}, index=[x.date() for x in pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert(r["meta"]["exchangeTimezoneName"])]).dropna()
        except Exception as e: err = str(e)[:50]
    return t, err
with P(16) as p: Q = dict(p.map(get, N))
print("실패", [(N[t], v) for t, v in Q.items() if isinstance(v, str)]); Q = {t: v[~v.index.duplicated(keep="last")] for t, v in Q.items() if not isinstance(v, str)}; pd.to_pickle((N, Q), f"{SP}/koru/top3/daily.pkl"); I = Q["069500.KS"]; S = [t for t in Q if t not in ("069500.KS", "EWY")]; C = pd.DataFrame({t: Q[t].c for t in S}).reindex(I.index); V = pd.DataFrame({t: Q[t].c * Q[t].v for t in S}).reindex(I.index); O = pd.DataFrame({t: Q[t].o for t in S}).reindex(I.index)
r = C.pct_change(fill_method=None).where(lambda z: z.abs() < .31); ri = I.c.pct_change(fill_method=None); oc = (C / O - 1).where(lambda z: z.abs() < .31); ioc = I.c / I.o - 1
sh = {"005930.KS": 5.92e9, "000660.KS": 7.1e8, "373220.KS": 2.34e8, "207940.KS": 7.1e7, "005380.KS": 2.09e8, "000270.KS": 3.95e8, "005490.KS": 8.4e7, "051910.KS": 7.06e7, "035420.KS": 1.6e8, "035720.KS": 4.44e8, "068270.KS": 1.9e8, "105560.KS": 3.9e8, "012450.KS": 5.1e7, "329180.KS": 8.9e7, "034020.KS": 6.4e8, "006400.KS": 7.5e7, "055550.KS": 5e8, "028260.KS": 1.75e8, "402340.KS": 1.35e8, "012330.KS": 9.2e7}; CAP = pd.DataFrame({t: C[t] * n for t, n in sh.items() if t in C}).shift(1); L20 = V.rolling(20, min_periods=10).mean().shift(1); L1 = V.shift(1)
def topk(M, k): a = M.fillna(-1).values; o = np.argsort(-a, 1)[:, :k]; return pd.Series([[M.columns[j] for j in q] for q in o], index=M.index)
inc = L20[CAP.columns].where(CAP.rank(axis=1, ascending=False) <= 10); PK = {"삼전·닉스 고정": pd.Series([["005930.KS", "000660.KS"]] * len(I), index=I.index), "20일 거래대금 1~2등": topk(L20, 2), "전날 거래대금 1~2등": topk(L1, 2), "20일 거래대금 1~3등": topk(L20, 3), "시총 1~2등(대략)": topk(CAP, 2), "시총 10등 안 거래대금 1~2등": topk(inc, 2)}
yr = pd.Series([d.year for d in I.index], index=I.index); st = pd.Timestamp("2021-12-23").date(); ok = pd.Series([d >= st for d in I.index], index=I.index)
def m(R, p): return pd.Series([np.nanmean([R.at[d, t] for t in s]) for d, s in p.items()], index=p.index)
for n, p in PK.items():
    a, b = m(r, p), m(oc, p); w = lambda q: f"{a[q].corr(ri[q]):.2f}/{(np.sign(a[q]) == np.sign(ri[q])).mean():.0%}"; print(f"{n:18s} 5년 {w(ok)} | " + " ".join(f"{y} {w(ok & (yr == y))}" for y in range(2022, 2027)) + f" | 시가→종가 5년 {b[ok].corr(ioc[ok]):.2f}")
for n in ("20일 거래대금 1~2등", "시총 1~2등(대략)", "시총 10등 안 거래대금 1~2등"):
    p = PK[n][ok].map(lambda s: "·".join(sorted(N[t] for t in s))); q = p.groupby([f"{d.year}-{(d.month - 1) // 3 + 1}Q" for d in p.index]).agg(lambda z: z.value_counts().index[0] + f" {z.value_counts(normalize=True).iloc[0]:.0%}"); print("==", n, q.to_dict())
