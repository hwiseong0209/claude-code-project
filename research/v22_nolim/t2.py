import sys; SP = sys.argv[1]; sys.path[:0] = [f"{SP}/v22/nolim", f"{SP}/night"]
import t, numpy as np, pandas as pd, json, urllib.request
from multiprocessing import Pool
PE = (("2000-01-03", None, "2000~"), ("2010-01-01", None, "2010~"), ("2021-12-22", None, "5년"), ("2024-12-22", None, "최근2년"))
def one(h): return h, t.E.run(dict(t.MK["NDX"]), **t.bc(hold=h))[0]
if __name__ == "__main__":
    with Pool(4) as pl: H = dict(pl.imap_unordered(one, [10, 20, 30, 40, 50, 60, 80, 120]))
    for h in sorted(H): print(f"보유 {h}일", " | ".join("{} {:.1f}/{:.1f}".format(l, *t.ste(H[h], a, b)) for a, b, l in PE))
    R = pd.read_pickle(f"{SP}/v22/nolim/R.pkl"); m = t.MK["NDX"]; P = m["P"]; ix = m["idx"]; B = t.B0["bounce"]; a, b = R["지금 v22", "NDX"], R["반등 (나) 20일저점 따라", "NDX"]; c0 = R["반등 규칙 없음", "NDX"]
    s1, s2 = (pd.Series(t.sig(P.to_numpy(), dict(B, mode=k)), ix) for k in (None, "나")); u = (s1 | s2); gid = (u != u.shift()).cumsum()
    print("반등 구간별 (지금 / 나 / 규칙없음 계좌 수익)")
    for _, g in u[u].groupby(gid[u]):
        if g.index[0] < pd.Timestamp("2000-01-03"): continue
        i, j = ix.get_loc(g.index[0]) - 1, min(ix.get_loc(g.index[-1]) + 3, len(ix) - 1); f = lambda e: e.iloc[j] / e.iloc[i] - 1; print(f"  {g.index[0]:%Y-%m-%d}~{g.index[-1]:%m-%d} 지금 {int(s1[g.index].sum())}일 {f(a):+.0%} | 나 {int(s2[g.index].sum())}일 {f(b):+.0%} | 없음 {f(c0):+.0%} | 지수 {P.iloc[j]/P.iloc[i]-1:+.0%}")
    y = json.load(urllib.request.urlopen(urllib.request.Request("https://query1.finance.yahoo.com/v8/finance/chart/QQQ?range=2y&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = pd.Series(y["indicators"]["quote"][0]["close"], pd.to_datetime(y["timestamp"], unit="s", utc=True).tz_convert("America/New_York").strftime("%Y-%m-%d")).dropna(); print(q.tail(25).round(2).to_dict()); print("250일선", round(q.rolling(250).mean().iloc[-1], 2), "앞 20일 최저 종가", round(q.iloc[-21:-1].min(), 2), q.iloc[-21:-1].idxmin())
    for k in (None, "가", "나", "다", "라"): z = pd.Series(t.sig(q.to_numpy(), dict(B, mode=k, lag=0)), q.index); print("지금 반등 상태", k or "40일", bool(z.iloc[-1]), "최근 켜진 날", list(z.tail(25)[z.tail(25)].index[[0, -1]]) if z.tail(25).any() else None)
