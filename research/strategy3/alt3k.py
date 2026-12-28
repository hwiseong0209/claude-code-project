"""alt3.py에 이어 두 번째 시도(12/28): 전략 3을 한 종목이 아니라 k종목에 똑같이 나눠 삼. 속슬 1차 신호가 오면 전부 팔고 갈아탐. 첫 시도(1종목)가 불합격이라 새로 정한 것임을 적어 둠.
결과 보기 전 정함: 주 후보 k = 3, 4거래일. 겹치면 많이 빠진 종목부터(drop20.py에서 깊이 빠질수록 좋았으므로). 이웃 k = 2·5, 5거래일. 합격 기준은 alt3.py와 같고 무작위로도 봄.
결과: 전략 3은 나눠 사도 불합격(3종목 +495%, 무작위 나음 52%). 비교로 본 볼린저 3종목은 +1,161%/-40%, 무작위 나음 100% -> strategy2/alternate_k.py."""
from alt3 import *
def altk(T1, X, key, C, O_, k=3, use1=True, tr=False):
    ev = sorted(([(v[0][3], 0, 0., n) for n, v in T1.items()] if use1 else []) + [(d, 1, -z, i) for i, (d, z) in enumerate(zip(X.d, X[key]))]); R = list(X.itertuples()); eq = 1.; H = []; free = pd.Timestamp("2000"); sx = C["SOXL"]; out = []
    def close(o, e, r):
        nonlocal eq
        eq += o[1] * r; H.remove(o); out.append((o[0].d, e, o[1], r, o[0].st, o[0].s, o[0].p))
    for d, w, _, i in ev:
        for o in sorted([o for o in H if o[0].e <= d], key=lambda o: o[0].e): close(o, o[0].e, o[0].r)
        if w == 1:
            if d >= free and len(H) < k and R[i].s not in [o[0].s for o in H]: a = min(eq / k, eq - sum(o[1] for o in H)); H.append((R[i], a))
            continue
        t = d
        for o in list(H):
            x = o[0]; z = O_[x.s]; j = min(z.index.searchsorted(d), len(z) - 1); t2 = max(z.index[j], d); r, e = (z.iloc[j] / x.p - 1 - FEE, t2) if x.e > t2 else (x.r, x.e); close(o, e, r); t = max(t, e)
        g = 0.; pn = sx.iloc[sx.index.searchsorted(t, side="right") - 1]
        for u in T1[i]:
            r = u[5] if u[3] >= t else (1 + u[5] + FEE) * u[9] / pn - 1 - FEE; b = max(u[3], t)
            if u[4] > b: g += .5 * r; out.append((b, u[4], eq * .5, r, 1, "SOXL", pn if u[3] < t else u[9]))
        eq *= 1 + g; free = max(u[4] for u in T1[i])
    for o in sorted(list(H), key=lambda o: o[0].e): close(o, o[0].e, o[0].r)
    return pd.DataFrame(out, columns="d e a r st s p".split()), eq
def repk(n, T, eq, C):
    v = mtm(T, C); w = v / v.cummax() - 1; y = v.resample("YE").last(); mo = v.resample("ME").last().pct_change().dropna(); o = T[T.st != 1]; n1 = T[T.st == 1].groupby("e").ngroups; f = lambda q: f"{(lambda z: (z.dropna() < 0).mean())(v.shift(-6 * q) / v - 1):.0%}"; print(f"{n}: {eq - 1:+.0%} 낙폭 {w.min():.0%} ({w.idxmin():%y-%m-%d}) | 2025 {y.iloc[1] - 1:+.0%} 2026 {y.iloc[-1] / y.iloc[1] - 1:+.0%} | 월 {(n1 + len(o)) / 24:.1f}번(속슬 {n1}, 다른 {len(o)} 한 번 {o.r.mean():+.2%} 승 {(o.r > 0).mean():.0%}) 마이너스 달 {(mo < 0).sum()}/{len(mo)} 최악 {mo.min():+.0%} | 석 달 뒤 손실 {f(91)} 여섯 달 {f(182)}")
if __name__ == "__main__":
    T1, V, X2, C, O_ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); D = data()
    def dp(X): return X.assign(dp=[-(D[s].c[:d - pd.Timedelta("9h")].iloc[-1 if d.normalize() not in D[s].index[-0:] else -1] / D[s].c[:d - pd.Timedelta("9h")].iloc[-21] - 1) for s, d in zip(X.s, X.d)])
    V = {m: V[m][V[m].d < "2026-12-24"].reset_index(drop=True) for m in V}
    for m in V: V[m]["dp"] = [(lambda c: -(c.iloc[-1] / c.iloc[-21] - 1))(D[s].c[D[s].index < d.normalize()]) for s, d in zip(V[m].s, V[m].d)]
    assert V[4].dp.min() >= .299; X2["dp"] = 0.; g = np.random.default_rng(3); base = altk(T1, V[4].iloc[:0], "dv", C, O_)[1]; e1 = altk(T1, V[4], "dv", C, O_, 1)[1]; print("한 종목 맞춰 보기(alt3와 같아야 함)", f"{e1 - 1:+.1%} {alt(T1, V[4], 'dv', C, O_)[1] - 1:+.1%}"); repk("전략 1만", *altk(T1, V[4].iloc[:0], "dv", C, O_), C)
    for m in (4, 5):
        for k in (1, 2, 3, 5):
            X = V[m]; w = np.array([altk(T1, X.assign(z=g.random(len(X))), "z", C, O_, k)[1] for _ in range(40)]); repk(f"## 1+3 {m}거래일 {k}종목 많이 빠진 것부터", *altk(T1, X, "dp", C, O_, k), C); print(f"     거래대금 순 {altk(T1, X, 'dv', C, O_, k)[1] - 1:+.0%} | 무작위 40번 중간 {np.median(w) - 1:+.0%} 하위10% {np.quantile(w, .1) - 1:+.0%} 전략 1만보다 나음 {(w > base).mean():.0%}")
    repk("전략 3만 3종목 4거래일", *altk(T1, V[4], "dp", C, O_, 3, False), C); repk("전략 3만 5종목 4거래일", *altk(T1, V[4], "dp", C, O_, 5, False), C)
    for k in (2, 3): w = np.array([altk(T1, X2.assign(z=g.random(len(X2))), "z", C, O_, k)[1] for _ in range(40)]); repk(f"1+2 볼린저 {k}종목 거래대금 순", *altk(T1, X2, "dv", C, O_, k), C); print(f"     무작위 중간 {np.median(w) - 1:+.0%} 하위10% {np.quantile(w, .1) - 1:+.0%} 나음 {(w > base).mean():.0%}")
