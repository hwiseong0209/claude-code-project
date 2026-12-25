"""규칙을 만들 때 안 쓴 종목에서도 '120분까지 30 이하' 조건이 나은가. 야후 60분봉(약 2.9년, 04~20시), 밤은 가격 그대로. 손절은 종목 변동에 맞춤(속슬 -20% = 하루 4%)."""
import sys, json, urllib.request as U, numpy as np, pandas as pd, os; from concurrent.futures import ThreadPoolExecutor; from multiprocessing import Pool; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from both import sim, s
T = "SOXL SOXX NVDA AMD AVGO QQQ MU SMH TSM INTC MRVL LRCX AMAT KLAC ARM QCOM ASML TSLA XLK SPY AAPL MSFT META AMZN GOOGL PLTR NFLX TQQQ TECL IWM COIN MSTR ORCL CRM ADBE UBER BA JPM XOM LLY".split()
def dl(t):
    for k in range(3):
        try: r = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=730d&interval=60m&includePrePost=true", headers={"User-Agent": "Mozilla/5.0"}), timeout=25))["chart"]["result"][0]; break
        except Exception as e: err = e; r = None
    if r is None: print(t, repr(err)[:60]); return t, None
    q = r["indicators"]["quote"][0]; d = pd.DataFrame({a: q[b] for a, b in zip("ohlcv", ("open", "high", "low", "close", "volume"))}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York")).dropna(); d = d[~d.index.duplicated()].sort_index()
    m = d.c.rolling(5, center=True, min_periods=3).median(); d = d[(d.c / m - 1).abs() < .15]; m = m[d.index]; d["l"] = np.maximum(d.l, np.minimum(d.o, d.c) * .93); d["h"] = np.minimum(d.h, np.maximum(d.o, d.c) * 1.07); return t, d
def job(a):
    t, z = a; dy = z.c.resample("1D").last().dropna().pct_change().abs().median(); st = max(.02, .2 * dy / .04); return t, {m: sim(z, m, stop=st).assign(tk=t) for m in "ABC"}
if __name__ == "__main__":
    p = f"{SP}/x/yh60.pkl"
    if os.path.exists(p): D = pd.read_pickle(p)
    else:
        with ThreadPoolExecutor(6) as e: D = [x for x in e.map(dl, T) if x[1] is not None]
        pd.to_pickle(D, p)
    print("종목", len(D), D[0][1].index[0], D[0][1].index[-1], "분", sorted(set(D[0][1].index.strftime("%H:%M")))[:20])
    with Pool(4) as q: O = q.map(job, D, chunksize=1)
    pd.to_pickle(O, f"{SP}/x/others.pkl"); print("SOXL(야후 60분봉)"); [print("  ", m, s(O[0][1][m])) for m in "ABC"]; O = O[1:]
    f = lambda v: f"{len(v)}번 승 {(v > 0).mean():.0%} 손익비 {v[v > 0].mean() / -v[v <= 0].mean():.2f} 본전 {1 / (1 + v[v > 0].mean() / -v[v <= 0].mean()):.0%} 평균 {v.mean():+.2%}"; print(f"안 쓴 {len(O)}종목")
    Y = {m: pd.concat([x[1][m] for x in O]) for m in "ABC"}; [print("  ", m, f(Y[m].r.values), "| 전체 번 돈(합)", f"{Y[m].r.sum():+.1%}") for m in "ABC"]
    a = Y["A"]; print("   A 중 120분도 30 이하", f(a.r[a.r2 <= 30].values), "\n   A 중 120분은 30 위  ", f(a.r[a.r2 > 30].values)); M = pd.DataFrame({m: {x[0]: x[1][m].r.mean() for x in O} for m in "ABC"}); W = pd.DataFrame({m: {x[0]: x[1][m].r.sum() for x in O} for m in "ABC"})
    for m in "BC": print(f"   {m}가 A보다 평균이 나은 종목 {(M[m] > M.A).sum()}/{len(M)}, 번 돈 합이 나은 종목 {(W[m] > W.A).sum()}/{len(M)}")
