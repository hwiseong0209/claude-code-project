"""전체 규칙에 '-20%에서 나머지 절반 추매 → 본전(수수료 포함) 닿으면 바로 매도, 못 가면 1차가 -30/-40%에서 손절'을 넣음. 바꿀 기준은 rescue.py와 같음(2년·2024년·39종목 모두 평균이 낫고 최악이 크게 안 나빠질 것)."""
import sys, os, numpy as np, pandas as pd; from multiprocessing import Pool; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rescue import prep, sim2, s, FEE
def sim3(z, st, s2, p):
    b, r, K, zt, zc = p; c, o, h = b.c.values, b.o.values, b.trd.values; n = len(b); T = []; i = 30; armed = True; e4 = b.index.values + np.timedelta64(4, "h")
    while i < n:
        if r[i] > 30: armed = True
        if not (armed and h[i] and r[i] <= 30): i += 1; continue
        p0 = c[i]; P = [p0]; seen = res = False; why = "보유"; x = c[-1]; ex = e4[-1]; j = i
        while j + 1 < n:
            j += 1; a, e = K[j - 1], K[j]; q = zc[a:e]; k = 0; out = False
            if not res:
                w = np.where(q <= p0 * (1 - st))[0]
                if len(w):
                    k = w[0]
                    if len(P) == 2: x = q[k]; ex = zt[a + k]; why = "손절"; break
                    P.append(q[k]); res = True; k += 1
            if res:
                be = 2 / sum(1 / y for y in P) * (1 + FEE); w = np.where((q[k:] >= be) | (q[k:] <= p0 * (1 - s2)))[0]
                if len(w): x = q[k + w[0]]; ex = zt[a + k + w[0]]; why = "본전" if x >= be else "손절"; x = min(x, be) if x >= be else x; break
            elif h[j]:
                if r[j] >= 40 and c[j] / (len(P) / sum(1 / y for y in P)) - 1 - FEE > 0: x = c[j]; ex = e4[j]; why = "매도"; break
                if not seen and c[j] < o[j] and r[j] <= 26 and r[j] < r[i] and c[j] < p0: P.append(c[j])
                seen = True
        T.append((pd.Timestamp(e4[i]), pd.Timestamp(ex), sum(.5 * (x / y - 1 - FEE) for y in P), len(P), why, res)); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T, columns="d e r n why res".split())
def job(x): z = x[1]; k = max(.1, z.c.resample("1D").last().dropna().pct_change().abs().median() / .04); p = prep(z); return [sim2(z, .2 * k, prep=p)] + [sim3(z, .2 * k, y * k, p) for y in (.3, .4)] + [k]
if __name__ == "__main__":
    D = pd.read_pickle(f"{SP}/x/yh60.pkl"); J = pd.read_pickle(f"{SP}/x/J.pkl"); Y = D[0][1]; pj, py = prep(J), prep(Y)
    with Pool(4) as q: O = q.map(job, D[1:], chunksize=1)
    for i, (n, a, u) in enumerate((("지금(-20% 손절)", sim2(J, prep=pj), sim2(Y, prep=py)), ("추매→본전 매도/-30%", sim3(J, .2, .3, pj), sim3(Y, .2, .3, py)), ("추매→본전 매도/-40%", sim3(J, .2, .4, pj), sim3(Y, .2, .4, py)))):
        v = pd.concat([x[i].assign(k=x[3]) for x in O]); w = u[u.d < "2024-12-20"]; m = a.d < "2025-12-24"; print("##", n); print("  2년   ", s(a), f"앞 {a.r[m].mean():+.2%} 뒤 {a.r[~m].mean():+.2%}"); print("  2.9년 ", s(u)); print("  2024  ", s(w)); print("  39종목", f"{len(v)}번 승 {(v.r > 0).mean():.0%} 평균 {v.r.mean():+.3%} 속슬 변동 환산 {(v.r / v.k).mean():+.2%} 하위1% {(v.r / v.k).quantile(.01):+.0%}")
        if i: print("   물타기", [(f"{d:%y-%m-%d}", y, f"{x:+.1%}") for t in (a, u) for d, y, x in t.loc[t.res, ["d", "why", "r"]].values]); k = v[v.res]; print("   39종목 물타기", k.why.value_counts().to_dict()); better = sum(x[i].r.sum() > x[0].r.sum() for x in O); print("   번 돈 합이 지금보다 나은 종목", better, "/ 39")
