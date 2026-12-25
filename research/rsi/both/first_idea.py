"""끼워맞춤인가 시험인가: 결과 보기 전 첫 규칙(240분 RSI<=30 매수, >=45 매도, 추매·손절 없음) vs 지금 규칙 vs 아무 봉에서나 같은 방법으로 매매"""
import sys, os, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from both import bars, rsi, sim, FEE
J = pd.read_pickle(f"{SP}/x/J.pkl"); b = bars(J, 4); r = rsi(b.c.values)[0]; c, o, h = b.c.values, b.o.values, b.trd.values; n = len(b); f = lambda v: f"{len(v)}번 승 {(v > 0).mean():.0%} 손익비 {v[v > 0].mean() / -v[v <= 0].mean():.2f} 평균 {v.mean():+.2%} 최악 {v.min():+.1%} 전액복리 {np.prod(1 + v) - 1:+.0%}"
T = []; i = 30
while i < n:
    if h[i] and r[i] <= 30:
        j = next((k for k in range(i + 1, n) if h[k] and r[k] >= 45), n - 1); T.append((b.index[i], c[j] / c[i] - 1 - FEE)); i = j + 1
    else: i += 1
F = np.array([x[1] for x in T]); d = pd.DatetimeIndex([x[0] for x in T]); A = sim(J, "A"); a = A.r.values; print("첫 규칙 30→45", f(F)); [print("   ", k, f(F[m])) for k, m in (("앞 1년", d < "2025-12-24"), ("뒤 1년", d >= "2025-12-24"))]; print("지금 규칙   ", f(a)); print("첫 규칙 큰 3번 빼면", f"{np.prod(1 + np.sort(F)[:-3]) - 1:+.0%}")
zt = J.index.tz_localize(None).values; zc = J.c.values; K = np.searchsorted(zt, b.index.values + np.timedelta64(4, "h"))
def now(i):                       # 아무 봉 i 종가에 사고 지금 규칙대로 추매·매도·손절
    P = [c[i]]; seen = False; x = c[-1]
    for j in range(i + 1, n):
        q = zc[K[j - 1]:K[j]]; w = q[q <= P[0] * .8]
        if len(w): x = w[0]; break
        if h[j]:
            if r[j] >= 40 and c[j] / (len(P) / sum(1 / y for y in P)) - 1 - FEE > 0: x = c[j]; break
            if not seen and c[j] < o[j] and r[j] <= 26 and r[j] < r[i] and c[j] < P[0]: P.append(c[j])
            seen = True
    return sum(.5 * (x / y - 1 - FEE) for y in P)
def first(i): j = next((k for k in range(i + 1, n) if h[k] and r[k] >= 45), n - 1); return c[j] / c[i] - 1 - FEE
I = [i for i in range(30, n - 30) if h[i]]; g = np.random.default_rng(1)
for nm, fn, v in (("지금 규칙", now, a), ("첫 규칙", first, F)): R = np.array([fn(i) for i in I]); print(nm, "| 아무 봉에서 사면", f"{len(R)}봉 승 {(R > 0).mean():.0%} 평균 {R.mean():+.2%}", "| 무작위로 같은 횟수 골라 규칙보다 좋을 확률", f"{(g.choice(R, (20000, len(v))).mean(1) >= v.mean()).mean():.1%}")
