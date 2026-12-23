import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path[:0] = [f"{SP}/sig", f"{SP}/rsi"]; from ref import ref; FEE = .002
J = pd.read_pickle(f"{SP}/sig/J.pkl"); b, E, t = ref(J); T = t.r.values; d = pd.to_datetime(t.d); r, c, o, h = b.r.values, b.c.values, b.o.values, b.trd.values; zt = J.index.tz_localize(None).values; zc = J.c.values; en = b.index.values + np.timedelta64(4, "h"); K = np.searchsorted(zt, en); n = len(b)
def go(i):
    P = [c[i]]; seen = False; k = K[i]; x = c[-1]
    for j in range(i + 1, n):
        q = zc[k:K[j]]; k = K[j]
        if len(q) and q.min() <= P[0] * .8: x = q[np.argmax(q <= P[0] * .8)]; break
        if h[j]:
            if r[j] >= 40 and c[j] / (len(P) / sum(1 / y for y in P)) - 1 - FEE > 0: x = c[j]; break
            if not seen and c[j] < o[j] and r[j] <= 26 and r[j] < r[i] and c[j] < P[0]: P.append(c[j])
            seen = True
    return sum(.5 * (x / y - 1 - FEE) for y in P), j - i
I = [i for i in range(60, n - 30) if h[i]]; A = np.array([go(i) for i in I]); a = A[:, 0]; rr = r[I]; g = np.random.default_rng(1)
s = lambda x: f"{len(x)}번 승률 {(x > 0).mean():.0%} 평균 {x.mean():+.2%} 이길때 {x[x > 0].mean():+.1%} 질때 {x[x <= 0].mean():+.1%}"
print("규칙", s(T)); print("아무 봉에서나 사고 같은 방법으로 팔기", s(a)); print("RSI>40에서 샀을 때", s(a[rr > 40])); print("RSI 30~40", s(a[(rr > 30) & (rr <= 40)])); print("무작위 45번이 규칙보다 좋은 비율", f"{(g.choice(a, (100000, len(T))).mean(1) >= T.mean()).mean():.2%}")
m = g.choice(T, (100000, len(T))).mean(1); print("규칙 평균의 90% 범위", f"{np.quantile(m, .05):+.2%} ~ {np.quantile(m, .95):+.2%}", "0 이하", f"{(m <= 0).mean():.3%}"); srt = np.sort(T)[::-1]; print("큰 이익 3번 빼면", f"{srt[3:].mean():+.2%}", "큰거", srt[:3].round(3))
for a0, a1 in (("2024-12", "2025-06"), ("2025-06", "2025-12"), ("2025-12", "2026-06"), ("2026-06", "2027-01")):
    w = T[(d >= a0) & (d < a1)]; print(a0, "~", a1, s(w) if len(w) else "없음", "| 그냥 보유", f"{b.c[a0:a1].iloc[-1] / b.c[a0:a1].iloc[0] - 1:+.0%}")
print("2년 그냥 보유", f"{b.c.iloc[-1] / b.c.iloc[0] - 1:+.0%}", b.c.iloc[0], "낙폭", f"{(b.c / b.c.cummax() - 1).min():.0%}", "| 규칙 정한 돈 전부 계속", f"{np.prod(1 + T) - 1:+.0%}", "| 10%+10%", f"{np.prod(1 + T * .2) - 1:+.0%}")
