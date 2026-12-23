import sys, json, urllib.request, time, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/combo/core.py").read()); NY = "America/New_York"
def pull(iv, p1=None, p2=None, rng=None):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/SOXL?interval={iv}&includePrePost=true" + (f"&range={rng}" if rng else f"&period1={p1}&period2={p2}"); r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    d = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime([int(t) // 60 * 60 for t in r["timestamp"]], unit="s", utc=True).tz_convert(NY)).astype(float); d = d.dropna(subset=["c"]); d["o"] = d.o.fillna(d.c); d["h"] = d[["o", "h", "c"]].max(axis=1); d["l"] = d[["o", "l", "c"]].min(axis=1); d = d[~d.index.duplicated(keep="last")]; return d[(d.index.hour >= 4) & (d.index.hour < 20) & (d.index.weekday < 5)]
now = int(time.time()); m1 = []
for k in range(4):
    try: m1.append(pull("1m", now - (k + 1) * 7 * 86400 + 60, now - k * 7 * 86400))
    except Exception as e: print("1m", k, repr(e)[:90])
Y1 = pd.concat(m1).sort_index(); Y1 = Y1[~Y1.index.duplicated()]; Y5 = pull("5m", rng="60d"); pd.to_pickle((Y1, Y5), f"{SP}/v2/yh.pkl"); J = pd.read_pickle(f"{SP}/sig/J.pkl"); jd = J[(J.index.hour >= 4) & (J.index.hour < 20)]
print("야후 1분", Y1.index[0], Y1.index[-1], len(Y1), "5분", Y5.index[0], Y5.index[-1], len(Y5))
for nm, a, bb in (("1분", Y1, jd), ("5분", Y5, rs(jd, 5))):
    k = a.index.intersection(bb.index); reg = (k.hour * 60 + k.minute >= 570) & (k.hour < 16)
    for l, m in (("정규장", reg), ("장 밖", ~reg)): print(nm, l, "겹친 봉", m.sum(), "없는 봉(야후)", len([x for x in bb.index[(bb.index >= a.index[0]) & (bb.index <= a.index[-1])].difference(a.index) if ((x.hour * 60 + x.minute >= 570) & (x.hour < 16)) == (l == "정규장")]), {c: f"중앙 {(a.loc[k, c] / bb.loc[k, c] - 1).abs()[m].median():.3%} 0.2%넘게 {((a.loc[k, c] / bb.loc[k, c] - 1).abs()[m] > .002).mean():.1%}" for c in "ohlc"})
ov = J[~((J.index.hour >= 4) & (J.index.hour < 20))]
def cmp(nm, Y, base):
    lo, hi = Y.index[0] + pd.Timedelta(days=3), min(Y.index[-1], J.index[-1]); A = pd.concat([Y[["o", "h", "l", "c"]], ov[(ov.index >= Y.index[0])][["o", "h", "l", "c"]]]).sort_index(); B_ = J[J.index >= Y.index[0]]
    for m in TF:
        if m < base: continue
        a, bq = setups(rs(A, m), m, "D"), setups(rs(B_, m), m, "D"); f = lambda x: x[(x.t >= lo.tz_localize(None)) & (x.t <= hi.tz_localize(None))].drop_duplicates("t").set_index("t").px; a, bq = f(a), f(bq); k = a.index.intersection(bq.index); d = (a[k] / bq[k] - 1).abs(); print(f"   {nm} {m}분봉: 폴리곤 {len(bq)} 야후 {len(a)} 같은 때 {len(k)} | 지정가 차이 중앙 {d.median():.3%} 최대 {d.max():.2%} 같은 자리(0.1% 안) {(d < .001).sum()}")
cmp("야후1분", Y1, 5); cmp("야후5분", Y5, 5)
