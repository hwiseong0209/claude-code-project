import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path[:0] = [f"{SP}/sig", f"{SP}/rsi"]; from ref import ref; FEE = .002
J = pd.read_pickle(f"{SP}/sig/J.pkl"); b, E, t = ref(J); r, c, o, h = b.r.values, b.c.values, b.o.values, b.trd.values; m = J.c.values; zt = J.index.tz_localize(None).values; day = pd.Series(J.index.date).ne(pd.Series(J.index.date).shift()).values
g = np.r_[0, m[1:] / m[:-1] - 1]; inv = 100 * np.cumprod(1 - np.clip(g, -.9, .9)); en = b.index.values + np.timedelta64(4, "h"); K = np.searchsorted(zt, en); S = inv[np.maximum(K - 1, 0)]; n = len(b)
def go(i, add, out, stop):
    P = [S[i]]; seen = False; k = K[i]; x = S[-1]
    for j in range(i + 1, n):
        q = inv[k:K[j]]; k = K[j]
        if len(q) and q.min() <= P[0] * (1 - stop): x = q[np.argmax(q <= P[0] * (1 - stop))]; return P, x, j, "손절"
        if h[j]:
            if r[j] <= out and S[j] / (len(P) / sum(1 / y for y in P)) - 1 - FEE > 0: return P, S[j], j, "매도"
            if not seen and c[j] > o[j] and r[j] >= add and r[j] > r[i] and S[j] < P[0]: P.append(S[j])
            seen = True
    return P, x, n - 1, "보유"
def run(buy=70, add=74, out=60, stop=.2):
    i, armed, T = 15, True, []
    while i < n:
        if r[i] < buy: armed = True
        if not (armed and h[i] and r[i] >= buy): i += 1; continue
        P, x, j, w = go(i, add, out, stop); T.append((b.index[i], sum(.5 * (x / y - 1 - FEE) for y in P), len(P), w, (b.index[j] - b.index[i]).days)); armed = w == "매도"; i = j + 1
    return pd.DataFrame(T, columns="d r n why days".split())
s = lambda t: f"{len(t)}번 승률 {(t.r > 0).mean():.0%} 평균 {t.r.mean():+.2%} 이길때 {t.r[t.r > 0].mean():+.1%} 질때 {t.r[t.r <= 0].mean():+.1%} 손절 {(t.why == '손절').sum()} 계좌 {np.prod(1 + t.r) - 1:+.0%} | 반년씩 {[round(float(t.r[(t.d >= a) & (t.d < z)].mean() * 100), 1) for a, z in (('2024-12', '2025-06'), ('2025-06', '2025-12'), ('2025-12', '2026-06'), ('2026-06', '2027-01'))]}"
print("숏(뒤집은 규칙)", s(run())); a = np.array([sum(.5 * (q[1] / y - 1 - FEE) for y in q[0]) for q in (go(i, 74, 60, .2) for i in range(60, n - 30) if h[i])]); print("아무 때나 SOXS", len(a), f"승률 {(a > 0).mean():.0%} 평균 {a.mean():+.2%}")
for kw in (dict(buy=65), dict(buy=75, add=79), dict(buy=80, add=84), dict(out=50), dict(out=65), dict(stop=.1), dict(stop=.3)): print(kw, s(run(**kw)))
print("롱(지금 규칙)", s(t.assign(days=0)))
