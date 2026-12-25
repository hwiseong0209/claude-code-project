"""12/25 사용자 생각(결과 보기 전 기록): 1차 절반만 산 상태에서 -20%가 되면 손절 대신 나머지 절반을 사서 평단을 낮춤(손실 약 -10%).
그 뒤 손절선은 1차가 기준 -30/-40/없음. 추매까지 이미 한 거래는 지금처럼 -20% 손절. early=True면 '다음 봉이 끝나기 전' 밀린 경우만 물타기, 그 뒤엔 손절.
바꿀 기준: 최근 2년·2024년·39종목 모두에서 평균이 좋고 최악의 거래가 크게 나빠지지 않을 것."""
import sys, os, numpy as np, pandas as pd; from multiprocessing import Pool; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from both import bars, rsi, s, FEE
def sim2(z, st=.2, s2=None, early=False, prep=None):
    b, r, K, zt, zc = prep; c, o, h = b.c.values, b.o.values, b.trd.values; n = len(b); T = []; i = 30; armed = True; e4 = b.index.values + np.timedelta64(4, "h")
    while i < n:
        if r[i] > 30: armed = True
        if not (armed and h[i] and r[i] <= 30): i += 1; continue
        p0 = c[i]; P = [p0]; lim = p0 * (1 - st); seen = False; res = False; why = "보유"; x = c[-1]; lo = 0.; ex = e4[-1]; j = i
        while j + 1 < n:
            j += 1; a, e = K[j - 1], K[j]; q = zc[a:e]; k = 0; out = False
            while True:
                w = np.where(q[k:] <= lim)[0]
                if not len(w): break
                m = k + w[0]
                if len(P) == 1 and s2 is not None and not res and (not early or not seen): P.append(q[m]); res = True; lim = p0 * (1 - s2) if s2 < 1 else -1; k = m + 1; continue
                x = q[m]; ex = zt[a + m]; why = "손절"; out = True; break
            if len(q): lo = min(lo, sum(.5 * (q.min() / y - 1) for y in P))
            if out: break
            if h[j]:
                if r[j] >= 40 and c[j] / (len(P) / sum(1 / y for y in P)) - 1 - FEE > 0: x = c[j]; ex = e4[j]; why = "매도"; break
                if not seen and len(P) == 1 and c[j] < o[j] and r[j] <= 26 and r[j] < r[i] and c[j] < p0: P.append(c[j])
                seen = True
        T.append((pd.Timestamp(e4[i]), pd.Timestamp(ex), sum(.5 * (x / y - 1 - FEE) for y in P), len(P), why, res, lo)); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T, columns="d e r n why res lo".split())
def prep(z): b = bars(z, 4); zt = z.index.tz_localize(None).values; return b, rsi(b.c.values)[0], np.searchsorted(zt, b.index.values + np.timedelta64(4, "h")), zt, z.c.values
V = (("지금(-20% 손절)", {}), ("물타기→-30%", dict(s2=.3)), ("물타기→-40%", dict(s2=.4)), ("물타기→손절 없음", dict(s2=1)), ("다음 봉 전만 물타기→-30%", dict(s2=.3, early=True)), ("다음 봉 전만 물타기→-40%", dict(s2=.4, early=True)))
def o(x):
    t, z = x; dy = z.c.resample("1D").last().dropna().pct_change().abs().median() / .04; p = prep(z); return [sim2(z, max(.02, .2 * dy), **{k: (min(1, max(.02, v * dy)) if k == "s2" and v < 1 else v) for k, v in a.items()}, prep=p) for _, a in V]
if __name__ == "__main__":
    J = pd.read_pickle(f"{SP}/x/J.pkl"); D = pd.read_pickle(f"{SP}/x/yh60.pkl"); Y = D[0][1]; pj, py = prep(J), prep(Y)
    with Pool(4) as q: O = q.map(o, D[1:], chunksize=1)
    hd = lambda t: (t.e - t.d).dt.total_seconds().max() / 86400
    for i, (n, a) in enumerate(V):
        t, u = sim2(J, prep=pj, **a), sim2(Y, prep=py, **a); v = pd.concat([x[i] for x in O]); w = u[u.d < "2024-12-20"]; print("##", n); print("  2년  ", s(t), f"최장 {hd(t):.0f}일 들고 있는 중 최악 {t.lo.min():.0%}"); print("  2024 ", s(w), f"최장 {hd(w):.0f}일"); print("  39종목", f"{len(v)}번 승 {(v.r > 0).mean():.0%} 평균 {v.r.mean():+.2%} 최악 {v.r.min():+.0%} 최장 {hd(v):.0f}일")
        if a: [print("     물타기한 거래", nm, [(f"{d:%y-%m-%d}", f"{x:+.1%}", y, f"중간 {l:.0%}", f"{(e - d).days}일") for d, e, x, y, l in zip(k.d, k.e, k.r, k.why, k.lo)]) for nm, k in (("2년", t[t.res]), ("야후", u[u.res]))]; k = v[v.res]; print("     39종목 물타기만", f"{len(k)}번 승 {(k.r > 0).mean():.0%} 평균 {k.r.mean():+.2%}")
