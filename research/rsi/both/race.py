"""-20%에서 산 뒤 +11.4%(본전)가 먼저냐, 1차가 -30%(여기서 -12.5%)·-40%(-25%)가 먼저냐. 1분봉 2년(아무 때나 / 최근 5일 고점에서 -20% 처음 닿은 때) + 일봉 2010~(고가·저가)."""
import sys, json, urllib.request as U, numpy as np, pandas as pd; SP = sys.argv[1]; UP = .114
J = pd.read_pickle(f"{SP}/x/J.pkl"); c = J.c.resample("5min").last().dropna(); v = c.values; d = c.index
def race(i, dn):
    q = v[i + 1:]; a = np.argmax(q >= v[i] * (1 + UP)); b = np.argmax(q <= v[i] * (1 - dn)); a = a if len(q) and q[a] >= v[i] * (1 + UP) else 10**9; b = b if len(q) and q[b] <= v[i] * (1 - dn) else 10**9
    return None if a == b else (a < b, (d[i + 1 + min(a, b)] - d[i]).total_seconds() / 86400)
hi = c.rolling("5D").max().values; dd = v / hi - 1; ev, on = [], True
for i in range(300, len(v)):
    if dd[i] <= -.2 and on: ev.append(i); on = False
    elif dd[i] > -.1: on = True
for n, I in (("아무 때나(2시간마다)", range(300, len(v) - 1, 24)), ("5일 고점에서 -20% 처음 닿은 때", ev)):
    for dn, k in ((.125, "-30%"), (.25, "-40%")):
        r = [x for x in (race(i, dn) for i in I) if x]; w = np.array([x[0] for x in r]); t = np.array([x[1] for x in r]); e = w.mean() * 0 + (1 - w.mean()) * -(.5 * (1 - .8 * (1 - dn)) + .5 * dn) ; print(n, k, f"{len(r)}번 본전 먼저 {w.mean():.0%} 걸린 날 중간 {np.median(t):.1f} | 정한 돈 평균 {e:+.1%} (손절 -10%)")
r = json.load(U.urlopen(U.Request("https://query1.finance.yahoo.com/v8/finance/chart/SOXL?period1=1262304000&period2=1798761600&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=25))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; D = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")}, pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna(); C, H, L, O = (D[k].values for k in ("close", "high", "low", "open")); print("일봉", D.index[0].date(), D.index[-1].date(), "하루 폭(고-저) 11%↑", f"{(H / L - 1 >= .114).mean():.0%}")
mx = pd.Series(C).rolling(6).max().values; ev, on = [], True
for i in range(10, len(C)):
    if C[i] / mx[i] - 1 <= -.2 and on: ev.append(i); on = False
    elif C[i] / mx[i] - 1 > -.1: on = True
def dr(i, dn):
    up, lo = C[i] * (1 + UP), C[i] * (1 - dn)
    for j in range(i + 1, len(C)):
        if O[j] >= up: return 1., j - i, 0.
        if O[j] <= lo: return 0., j - i, O[j] / C[i] - 1
        a, b = H[j] >= up, L[j] <= lo
        if a and b: return .5, j - i, -dn
        if a: return 1., j - i, 0.
        if b: return 0., j - i, -dn
for dn, k in ((.125, "-30%"), (.25, "-40%")):
    for nm, I in (("전체 2010~", ev), ("최근 5년", [i for i in ev if D.index[i] >= pd.Timestamp("2021-12-24")])):
        r = [x for x in (dr(i, dn) for i in I) if x]; w = np.array([x[0] for x in r]); g = np.array([x[2] for x in r]); loss = np.where(w == 1, 0, (1 - np.where(w == .5, .5, 0)) * (.5 * (.8 * (1 + g) - 1) + .5 * g)); print("5일 안에 -20% 급락 뒤", nm, k, f"{len(r)}번 본전 먼저 {w.mean():.0%}(같은 날 둘 다 {int((w == .5).sum())}) 걸린 거래일 중간 {np.median([x[1] for x in r]):.0f} | 정한 돈 평균 {loss.mean():+.1%} 최악 {loss.min():+.0%} (손절 -10%)")
