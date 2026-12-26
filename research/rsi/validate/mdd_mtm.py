"""낙폭을 매일 평가액으로 다시 잼(전엔 거래가 끝난 시점끼리만). 비중 기준 1차 50%, 2차 나머지 50%. 4시간봉 종가마다, 그리고 봉 안 최저가까지. 하루 한 번(마지막 봉)으로 줄인 값이 v22(하루 종가)와 같은 잣대."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from early_tp import *
def path(p, mx, add):
    r, c, o, H, lo, K, zc, n = p.r, p.c, p.o, p.h, p.lo, p.K, p.zc, p.n; E = np.full(n, np.nan); W = np.full(n, np.nan); e = 1.; i = 30; armed = True; E[:30] = W[:30] = 1.
    while i < n:
        E[i] = W[i] = e
        if r[i] > 30: armed = True
        if not (armed and H[i] and r[i] <= 30) or i >= n - 1: i += 1; continue
        p1 = c[i]; p2 = 0; av = p1; j = i; s = 0; why = ""; val = lambda x: e * (1 + .5 * (x / p1 - 1 - FEE) + (.5 * (x / p2 - 1 - FEE) if p2 else 0))
        while j + 1 < n:
            j += 1
            if lo[j] <= p1 * .8: q = zc[K[j - 1]:K[j]]; x = q[np.argmax(q <= p1 * .8)]; W[j] = E[j] = val(x); why = "손절"; break
            W[j] = val(lo[j]); E[j] = val(c[j])
            if H[j]:
                if r[j] >= 40 and c[j] / av - 1 - FEE > 0: why = "매도"; break
                s += 1
                if not p2 and s <= mx and c[j] < o[j] and r[j] <= add and r[j] < r[i] and c[j] < p1: p2 = c[j]; av = 2 / (1 / p1 + 1 / p2)
        e = E[j]; armed = why == "매도" and r[j] > 30; i = j + 1
    return pd.DataFrame({"e": E, "w": W}, index=pd.DatetimeIndex(p.e)).ffill()
def d_(x): return (x / x.cummax() - 1).min()
if __name__ == "__main__":
    for nm, p in L[:2]:
        for n, mx, ad in (("지금 봇", 1, 26), ("열어둠", 999, 30)):
            q = path(p, mx, ad); z = g3(p, 40, None, mx, ad); assert abs(q.e.iloc[-1] / np.prod(1 + z.r) - 1) < 1e-6; q = q / q.e.iloc[0]; dy = q.e.groupby(q.index.date).last(); dy.index = pd.DatetimeIndex(dy.index); w = (q.w / q.e.cummax() - 1); print(f"{nm} {n}: {q.e.iloc[-1] - 1:+.0%} | 낙폭 거래끝 {dd(z.r):.0%} 하루 종가 {d_(dy):.0%} ({(dy / dy.cummax() - 1).idxmin().date()}) 봉 안 최저 {w.min():.0%} ({w.idxmin()})")
    sys.path.insert(0, "/home/user/claude-code-project/research/v22_backtest/yearly"); from failprob import mk; X = mk(("QQQ", 0, 0)); N = {"v": "v22", "h": "QQQ 보유", "s": "단순 250일선 3배"}
    for a, b in (("2024-12-31", None), ("2024-02-01", None), ("2010-03-11", "2023-12-31"), ("2000-01-03", None)):
        y = X[a:b]; print(a, "~", y.index[-1].date(), {N[k]: f"{y[k].iloc[-1] / y[k].iloc[0] - 1:+,.0%} 낙폭 {d_(y[k]):.0%} ({(y[k] / y[k].cummax() - 1).idxmin().date()})" for k in "vhs"})
