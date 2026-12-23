import sys; SP = sys.argv[1]; import numpy as np, pandas as pd; from multiprocessing import Pool
A = "SOXX NVDA AMD AVGO QQQ MU SNDK SMH TSM INTC MRVL LRCX AMAT KLAC ARM QCOM ASML TSLA XLK SPY AAPL MSFT META AMZN GOOGL PLTR NFLX".split()
def job(t):
    sys.path[:0] = [f"{SP}/day", f"{SP}/sig"]; import pipe as P, ref as RF
    z = P.clean(P.load(t, {}))[0][["o", "h", "l", "c", "v"]]; z = z[z.index.weekday < 5]; dy = z.c.resample("1D").last().dropna().pct_change().abs().median(); st = max(.02, .2 * dy / .04); b, E, T = RF.ref(z, stop=st); r, c, h = b.r.values, b.c.values, b.trd.values; zt = z.index.tz_localize(None).values; zc = z.c.values; en = b.index.values + np.timedelta64(4, "h"); k = np.searchsorted(zt, en); rng = np.random.default_rng(7); O = []
    for i in rng.choice(np.where(h[20:-1])[0] + 20, 250, replace=False):       # 아무 봉 종가에 절반 매수, 같은 매도·손절(추매 없음)
        x = c[-1]
        for j in range(i + 1, len(b)):
            w = zc[k[j-1]:k[j]]; w = w[w <= c[i] * (1 - st)]
            if len(w): x = w[0]; break
            if h[j] and r[j] >= 40 and c[j] / c[i] - 1 - .002 > 0: x = c[j]; break
        O.append(x / c[i] - 1 - .002)
    T1 = RF.ref(z, stop=st, add=0)[2]; return t, T.assign(tk=t, st=st), np.array(O), T1.r.values * 2
if __name__ == "__main__":
    with Pool(4) as p: R = p.map(job, A, chunksize=1)
    pd.to_pickle(R, f"{SP}/ofit/b.pkl"); y = pd.concat([x[1] for x in R]); f = lambda v: f"{len(v)}번 승 {(v > 0).mean():.0%} 손익비 {v[v > 0].mean() / -v[v <= 0].mean():.2f} 본전 {1 / (1 + v[v > 0].mean() / -v[v <= 0].mean()):.0%} 평균 {v.mean():+.2%}"
    print("27종목 같은 규칙", f(y.r.values), "| 플러스 종목", sum(x[1].r.mean() > 0 for x in R)); print("  추매 빼고 산 돈 기준", f(np.concatenate([x[3] for x in R]))); print("  아무 봉에서 삼(같은 매도·손절)", f(np.concatenate([x[2] for x in R]))); d = y.groupby(y.d.dt.to_period("W")).r.mean(); print("  주별로 묶은 t", round(d.mean() / d.std() * len(d) ** .5, 1), len(d)); u = np.array([x[3].mean() - x[2].mean() for x in R]); print("  아무 봉보다 나은 종목", int((u > 0).sum()), "/ 27"); S = "SOXX NVDA AMD AVGO MU SNDK SMH TSM INTC MRVL LRCX AMAT KLAC ARM QCOM ASML".split(); print("  반도체", f(y.r[y.tk.isin(S)].values), "| 그 외", f(y.r[~y.tk.isin(S)].values)); print({x[0]: round(x[1].r.mean() * 100, 2) for x in R})
