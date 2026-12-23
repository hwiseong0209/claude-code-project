import sys, json, urllib.request, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/t5.py").read().split("days = [")[0]); D1 = {}
for t in ("005930.KS", "000660.KS"):
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=1y&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; D1[t] = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close")}, index=[z.date() for z in pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert(Z)]).dropna()
g1 = pd.DataFrame({t: d.o / d.c.shift() - 1 for t, d in D1.items()}).dropna(); g1.columns = ["삼", "닉"]; j = g1.join(G[["삼", "닉"]], rsuffix="60").dropna(); j = j[j.index >= pd.Timestamp("2026-04-01").date()]; bad = j[((j.삼 - j.삼60).abs() > .005) | ((j.닉 - j.닉60).abs() > .005)]; print("일봉과 출발 등락률 다른 날", len(bad), "/", len(j)); print((bad * 100).round(1).to_string())
for t, d in D1.items(): print(t, d.loc[pd.Timestamp("2026-07-29").date():pd.Timestamp("2026-08-03").date()].round(0).to_string())
for n, a, b in (("4~5월", "2026-04-01", "2026-06-01"), ("6월~", "2026-06-02", "2026-12-22")):
    xs = [x for x in j.index if pd.Timestamp(a).date() <= x <= pd.Timestamp(b).date() and min(j.삼[x], j.닉[x]) >= .015]; o = []
    for x in xs:
        v = [Y[t, "60m"].loc[T(x, "09:00"):T(x, "09:30")].iloc[0] for t in D1 if len(Y[t, "60m"].loc[T(x, "09:00"):T(x, "09:30")])]
        if len(v) == 2: o.append([np.mean([z.c / z.o - 1 for z in v]), np.mean([z.l / z.o - 1 for z in v]), np.mean([z.h / z.o - 1 for z in v])])
    o = np.array(o); print(n, "둘 다 +1.5%↑ 출발", len(o), "일 | 실제 한국 주가 첫 1시간: 시가보다 오른 채 끝", f"{(o[:,0]>0).mean():.0%} 평균 {o[:,0].mean():+.2%} | 시가 대비 최저 {o[:,1].mean():+.2%} 최고 {o[:,2].mean():+.2%}")
R = pd.read_pickle(f"{SP}/koru/R12.pkl"); ok = ~R.d.isin(bad.index); e4 = R[(R.a == "09:03") & (R.d < pd.Timestamp("2026-06-02").date()) & (R.gap >= .015)]; print(e4[["d", "gap", "k", "hi", "lw"]].assign(**{c: (e4[c] * 100).round(1) for c in ("gap", "k", "hi", "lw")}).to_string(index=False)); V = R[(R.a == "09:03") & R.now.notna() & ok]; c = V.now >= .015
for n, q in (("9:03 둘 다 +1.5%↑", V[c]), ("〃 & 오르는 중", V[c & (V.mn > 0)]), ("〃 & 9시보다 내림", V[c & (V.mn <= 0)]), ("아무 날", V)): print("이상한 날 뺀", n, "익1손1.5", g(q["익1손1.509:14"]), "익2손1.5", g(q["익2손1.509:14"]), "월", round(len(q) / 6.6, 1))
z = R[(R.a == "09:03") & ok & (((R.now >= .015) & (R.mn > 0)) | ((R.d < pd.Timestamp("2026-06-02").date()) & (R.gap >= .015) & (R.k > 0)))]; print("4월~ 합치면", g(z["익1손1.509:14"]), g(z["익2손1.509:14"]))
