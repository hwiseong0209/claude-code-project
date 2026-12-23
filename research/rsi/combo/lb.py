import sys; SP = sys.argv[1]; from multiprocessing import Pool; import numpy as np, pandas as pd
A = "SOXL SOXX NVDA AMD AVGO QQQ MU SNDK SMH TSM INTC MRVL LRCX AMAT KLAC ARM QCOM ASML TSLA XLK SPY AAPL MSFT META AMZN GOOGL PLTR NFLX".split()
def job(t):
    G = {"__name__": "x"}
    if t != "SOXL":
        sys.path.insert(0, f"{SP}/day"); import pipe as P
        z = P.clean(P.load(t, {}))[0][["o", "h", "l", "c"]]; z = z[z.index.weekday < 5]; dy = z.c.resample("1D").last().dropna().pct_change().abs().median(); G |= {"J_": z.assign(v=1.), "STOP_": max(.02, .2 * dy / .040)}
    exec(open(f"{SP}/combo/lacore.py").read(), G); la, b, en, ZT, ZO, hd, r, c = (G[k] for k in ("la", "b", "en", "ZT", "ZO", "hd", "r", "c")); D = G["fills"](G["dets"]("D")); B0 = la(None, "rsi"); g0, g1 = la(D, "zone rsi"), la(D, "zone"); rng = np.random.default_rng(3); W = []
    for d in B0.d:
        i = b.index.get_loc(d); k = i + 1
        while k < len(b) and not (hd[k] and r[k] >= 40): k += 1
        lo, hi = np.searchsorted(ZT, en[i]), np.searchsorted(ZT, en[min(k, len(b) - 1)]); W.append(lo + np.where(ZO[lo:hi] < c[i])[0])
    n1 = (g1.n == 2).sum(); L = np.array([len(q) for q in W]); lo, hi = 1e-7, 1.
    for _ in range(60): m = (lo * hi) ** .5; lo, hi = (m, hi) if (1 - (1 - m) ** L).sum() < n1 else (lo, m)
    R = []
    for _ in range(300 if t == "SOXL" else 20):
        f = sorted(q[e] for q, e in zip(W, rng.geometric(m, len(W)) - 1) if e < len(q)); x = pd.DataFrame(dict(t=pd.DatetimeIndex(ZT[f]), px=ZO[f] + 0., st=0., tp=1e9, e=0, lowr=0, m=60, f=f)); R.append((la(x, "zone rsi"), la(x, "zone")))
    if t == "SOXL":
        for l, g, h in (("RSI 또는", g0, 0), ("만", g1, 1)): S = [x[h] for x in R]; mm = np.array([x.r.mean() for x in S]); a = np.array([np.prod(1 + x.r) - 1 for x in S]); print(f"SOXL 추매 {l} 오더블럭 {g.r.mean():+.2%} {np.prod(1 + g.r) - 1:+.0%} | 매 분 같은 확률 추매 평균 {mm.mean():+.2%} 계좌 중앙 {np.median(a):+.0%}, 추매 {np.mean([(x.n == 2).sum() for x in S]):.0f}번 | 우연이 더 좋을 확률 평균 {(mm >= g.r.mean()).mean():.1%} 계좌 {(a >= np.prod(1 + g.r) - 1).mean():.1%}", flush=True)
    st = G["STOP"]; f = lambda x, w: x.assign(tk=t, w=w, u=x.r / st); return pd.concat([f(B0, "지금"), f(la(None, ""), "추매없음"), f(g0, "RSI+OB"), f(g1, "OB만")] + [f(x[0], "RSI+우연") for x in R[:20]] + [f(x[1], "우연만") for x in R[:20]])
if __name__ == "__main__":
    with Pool(4) as p: y = pd.concat(p.map(job, A, chunksize=1)).reset_index(drop=True)
    y.to_pickle(f"{SP}/combo/lb.pkl"); q = y[y.tk != "SOXL"]; print("나머지 27종목")
    for w in ("지금", "추매없음", "RSI+OB", "OB만", "RSI+우연", "우연만"): v = q[q.w == w]; a = v.d < "2026-01-01"; g = v.groupby("tk").r.mean(); print(f"  {w:7s} {len(v):6d}번 승 {(v.r > 0).mean():.0%} 평균 {v.r.mean():+.3%} 손절폭 단위 {v.u.mean():+.4f} | 25년 {v.r[a].mean():+.2%} 26년 {v.r[~a].mean():+.2%} | 플러스 종목 {(g > 0).sum()}/27 | 추매 {(v.n == 2).mean():.0%} 추매한 거래 {v.r[v.n == 2].mean():+.2%}")
    k = q.groupby(["w", "tk"]).r.mean().unstack(0); print("  지금보다 나은 종목", {w: int((k[w] > k["지금"]).sum()) for w in ("RSI+OB", "OB만", "RSI+우연")}, "| RSI+OB가 RSI+우연보다 나은 종목", int((k["RSI+OB"] > k["RSI+우연"]).sum()))
