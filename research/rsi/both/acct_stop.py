"""12/25 사용자 생각: 1차만 들고 -15%에 닿으면 나머지 추매, 정한 돈 전체 기준 -10%면 손절. 매도는 지금과 같음.
B = 모든 경우 계좌 -10% 손절(RSI 26 추매한 거래도). C = -15% 추매한 거래만 계좌 -10%, RSI 추매는 -20% 그대로. D = 새 추매 없이 계좌 -10% 손절만. 바꿀 기준은 rescue.py와 같음."""
import sys, os, numpy as np, pandas as pd; from multiprocessing import Pool; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rescue import prep, s, FEE
def sim5(z, p, st=.2, lv=0, acct=None, allc=True):
    b, r, K, zt, zc = p; c, o, h = b.c.values, b.o.values, b.trd.values; n = len(b); T = []; i = 30; armed = True; e4 = b.index.values + np.timedelta64(4, "h")
    while i < n:
        if r[i] > 30: armed = True
        if not (armed and h[i] and r[i] <= 30): i += 1; continue
        p0 = c[i]; P = [p0]; seen = lad = False; why = "보유"; x = c[-1]; ex = e4[-1]; j = i; lim = p0 * (1 - st)
        L = lambda: (1 - acct) / sum(.5 / y for y in P)
        while j + 1 < n:
            j += 1; a, e = K[j - 1], K[j]; q = zc[a:e]; k = 0
            if lv and len(P) == 1:
                u = np.where(q <= p0 * (1 - lv))[0]
                if len(u):
                    k = u[0]
                    if q[k] > lim: P.append(q[k]); lad = True; lim = L() if acct else lim; k += 1
            w = np.where(q[k:] <= lim)[0]
            if len(w): x = q[k + w[0]]; ex = zt[a + k + w[0]]; why = "손절"; break
            if h[j]:
                if r[j] >= 40 and c[j] / (len(P) / sum(1 / y for y in P)) - 1 - FEE > 0: x = c[j]; ex = e4[j]; why = "매도"; break
                if not seen and len(P) == 1 and c[j] < o[j] and r[j] <= 26 and r[j] < r[i] and c[j] < p0:
                    P.append(c[j])
                    if acct and allc: lim = L()
                seen = True
        T.append((pd.Timestamp(e4[i]), pd.Timestamp(ex), sum(.5 * (x / y - 1 - FEE) for y in P), len(P), why, lad)); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T, columns="d e r n why lad".split())
V = (("A 지금", {}), ("B -15% 추매 + 모두 계좌 -10%", dict(lv=.15, acct=.1)), ("C -15% 추매만 계좌 -10%", dict(lv=.15, acct=.1, allc=False)), ("D 추매 추가 없이 모두 계좌 -10%", dict(acct=.1)))
def job(x): z = x[1]; k = max(.1, z.c.resample("1D").last().dropna().pct_change().abs().median() / .04); p = prep(z); return [sim5(z, p, .2 * k, **{a: (v * k if a in ("lv", "acct") else v) for a, v in kw.items()}).assign(k=k) for _, kw in V]
if __name__ == "__main__":
    D = pd.read_pickle(f"{SP}/x/yh60.pkl"); J = pd.read_pickle(f"{SP}/x/J.pkl"); Y = D[0][1]; pj, py = prep(J), prep(Y)
    with Pool(4) as q: O = q.map(job, D[1:], chunksize=1)
    A0 = sim5(J, pj).set_index("d")
    for i, (n, kw) in enumerate(V):
        a, u = sim5(J, pj, **kw), sim5(Y, py, **kw); v = pd.concat([x[i] for x in O]); w = u[u.d < "2024-12-20"]; m = a.d < "2025-12-24"; print("##", n); print("  2년 ", s(a), f"앞 {a.r[m].mean():+.2%} 뒤 {a.r[~m].mean():+.2%}"); print("  2.9년", s(u)); print("  2024", s(w)); print("  39종목", f"{len(v)}번 승 {(v.r > 0).mean():.0%} 평균 환산 {(v.r / v.k).mean():+.2%}", "나은 종목", sum((x[i].r.sum() > x[0].r.sum()) for x in O))
        if i: print("   지금과 달라진 거래", [(f"{d:%y-%m-%d %H}", f"{A0.r[d]:+.1%}" if d in A0.index else "없음", f"{x:+.1%}", y, k) for d, x, y, k in zip(a.d, a.r, a.why, a.n) if d not in A0.index or abs(A0.r[d] - x) > 1e-6])
