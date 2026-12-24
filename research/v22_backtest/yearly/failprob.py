"""v22를 아무 날 시작했을 때 1·3·5년 뒤 손해/반토막/지수보다 못할 확률. 본 시장 vs 안 본 시장. v22 숫자 그대로."""
import sys, time, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore"); R = __file__.split("/research/")[0]; sys.path[:0] = [f"{R}/src", f"{R}/bot"]
import final_engine as E, nasdaq_bot as NB; from multiprocessing import Pool
def mk(a):
    tgt, hrs, lag = a; _c = {}
    def L(t):
        tt = tgt if t == "%5EIXIC" and tgt != "QQQ" else t   # QQQ는 나스닥종합을 그대로 씀
        if tt not in _c:
            _c[tt] = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tt}?period1=-1420070400&period2={int(time.time())}&interval=1d")
            if tt == tgt and hrs: r = _c[tt]["chart"]["result"][0]; r["timestamp"] = [x + hrs * 3600 for x in r["timestamp"]]
        return _c[tt]
    E.LOADER = L; m = E.market("IXIC" if tgt != "QQQ" else "NDX"); idx = m["idx"]
    if lag:
        for k in ("vix", "vix3m", "tnx", "smh", "qqq"): m[k] = m[k].shift(lag)
    P = pd.Series(m["P"], idx); r3 = pd.Series(m["r3"], idx); on = (P > P.rolling(250).mean()).shift(1).fillna(False).astype(bool); sw = on.astype(int).diff().abs().fillna(0)
    X = pd.DataFrame({"v": E.run(m, **NB.PARAMS)[0], "s": (1 + np.where(on, r3, E.cash_series(idx)) - sw * .001).cumprod(), "h": (1 + pd.Series(m["r1"], idx)).cumprod()}); X = X[X.index <= "2026-12-23"]; return X[X.index >= idx[250]] if tgt != "QQQ" else X[X.index >= "1999-12-31"]
def roll(X, n):
    v, h, s = X.v.values, X.h.values, X.s.values
    if len(v) <= n + 250: return None
    i = np.arange(0, len(v) - n, 5); rv = v[i + n] / v[i]; lo = pd.Series(v).rolling(n + 1).min().values[i + n] / v[i]; return dict(손해=(rv < 1).mean(), 반토막=(lo <= .5).mean(), 지수못이김=(rv < h[i + n] / h[i]).mean(), 단순못이김=(rv < s[i + n] / s[i]).mean(), 중간=np.median(rv) - 1, 하위10=np.quantile(rv, .1) - 1)
if __name__ == "__main__":
    J = [("QQQ", 0, 0), ("%5EIXIC", 0, 0), ("%5ENDX", 0, 0), ("%5EGSPC", 0, 0), ("000001.SS", 13, 1), ("399001.SZ", 13, 1), ("%5EHSI", 13, 1), ("%5EN225", 13, 1), ("%5EGDAXI", 6, 1)]
    with Pool(4) as p: D = dict(zip([j[0] for j in J], p.map(mk, J, chunksize=1)))
    G = {"본 것: 나스닥100 2000~": [D["QQQ"]], "안 본 옛 나스닥 72~99": [D["%5EIXIC"][:"1999"]], "안 본 S&P 50~99": [D["%5EGSPC"]["1950":"1999"]], "다른 나라 5개 평균": [D[k] for k in ("000001.SS", "399001.SZ", "%5EHSI", "%5EN225", "%5EGDAXI")]}
    for g, L in G.items():
        print(g, [f"{x.index[0].year}~{x.index[-1].year}" for x in L])
        for y in (1, 3, 5): q = pd.DataFrame([z for z in (roll(x, 252 * y) for x in L) if z]).mean(); print(f"   {y}년 뒤", " ".join(f"{k} {v:+.0%}" if k in ("중간", "하위10") else f"{k} {v:.0%}" for k, v in q.items()))
