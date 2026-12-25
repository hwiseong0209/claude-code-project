"""12/25 사용자 생각: 1차만 들고 있을 때 -X%에 닿으면 나머지 절반 추매, 손절선은 1차가 -20% 그대로, 매도는 지금과 같음(RSI>=40+수익). 기존 RSI 26 추매도 그대로(먼저 온 쪽). 바꿀 기준은 rescue.py와 같음."""
import sys, os, numpy as np, pandas as pd; from multiprocessing import Pool; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rescue import prep, s, FEE
def sim4(z, st, lv, p):
    b, r, K, zt, zc = p; c, o, h = b.c.values, b.o.values, b.trd.values; n = len(b); T = []; i = 30; armed = True; e4 = b.index.values + np.timedelta64(4, "h")
    while i < n:
        if r[i] > 30: armed = True
        if not (armed and h[i] and r[i] <= 30): i += 1; continue
        p0 = c[i]; P = [p0]; seen = lad = False; why = "보유"; x = c[-1]; ex = e4[-1]; j = i; lo = p0
        while j + 1 < n:
            j += 1; a, e = K[j - 1], K[j]; q = zc[a:e]; w = np.where(q <= p0 * (1 - st))[0]; m = w[0] if len(w) else len(q)
            if lv and len(P) == 1:
                u = np.where(q[:m + 1] <= p0 * (1 - lv))[0]
                if len(u) and u[0] < m: P.append(q[u[0]]); lad = True
            if len(q): lo = min(lo, q[:m + 1].min())
            if len(w): x = q[m]; ex = zt[a + m]; why = "손절"; break
            if h[j]:
                if r[j] >= 40 and c[j] / (len(P) / sum(1 / y for y in P)) - 1 - FEE > 0: x = c[j]; ex = e4[j]; why = "매도"; break
                if not seen and len(P) == 1 and c[j] < o[j] and r[j] <= 26 and r[j] < r[i] and c[j] < p0: P.append(c[j])
                seen = True
        T.append((pd.Timestamp(e4[i]), pd.Timestamp(ex), sum(.5 * (x / y - 1 - FEE) for y in P), len(P), why, lad, lo / p0 - 1)); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T, columns="d e r n why lad lo".split())
L = (0, .05, .08, .10, .12, .15, .17, .19)
def job(x): z = x[1]; k = max(.1, z.c.resample("1D").last().dropna().pct_change().abs().median() / .04); p = prep(z); return [sim4(z, .2 * k, l * k, p).assign(k=k) for l in L]
if __name__ == "__main__":
    D = pd.read_pickle(f"{SP}/x/yh60.pkl"); J = pd.read_pickle(f"{SP}/x/J.pkl"); Y = D[0][1]; pj, py = prep(J), prep(Y)
    with Pool(4) as q: O = q.map(job, D[1:], chunksize=1)
    for i, l in enumerate(L):
        a, u = sim4(J, .2, l, pj), sim4(Y, .2, l, py); v = pd.concat([x[i] for x in O]); w = u[u.d < "2024-12-20"]; m = a.d < "2025-12-24"; print("##", f"추매 -{l:.0%}" if l else "지금"); print("  2년 ", s(a), f"앞 {a.r[m].mean():+.2%} 뒤 {a.r[~m].mean():+.2%}"); print("  2024", s(w)); print("  39종목", f"{len(v)}번 승 {(v.r > 0).mean():.0%} 평균 환산 {(v.r / v.k).mean():+.2%}")
        if l: t = a[a.lad]; print(f"  이 추매를 한 거래 {len(t)}번 이김 {(t.r > 0).sum()}", [(f"{d:%y-%m-%d}", f"{x:+.1%}") for d, x in zip(t.d, t.r)], "| 39종목", f"{int(v.lad.sum())}번 승 {(v.r[v.lad] > 0).mean():.0%}")
    a = sim4(J, .2, 0, pj); print("-19% 닿은 거래", [(f"{d:%y-%m-%d}", w, f"{l:.1%}", n) for d, w, l, n in zip(a.d, a.why, a.lo, a.n) if l <= -.19]); print("-10~-20%에서 이긴 8번의 최저", [(f"{d:%y-%m-%d}", f"{l:.1%}", n, f"{r:+.1%}") for d, w, l, n, r in zip(a.d, a.why, a.lo, a.n, a.r) if -.2 < l <= -.1])
