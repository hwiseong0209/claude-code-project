"""한 통장으로 전략을 번갈아 쓰기(12/28 사용자 생각). 돈이 비어 있을 때 먼저 온 신호를 하고, 끝나면 다음 신호를 기다림.
전략 1 = 속슬 RSI(1차 50% + 2차 50%), 전략 2 = 볼린저 2.5표준편차(한 종목 전액). 2024-12-24~2026-12-24, 비용 0.2%, 낙폭은 4시간봉마다 평가손실까지.
결과 보기 전 정함: 주 방법 '가' = 들고 있는 것이 끝날 때까지 다른 신호는 안 봄. 비교 '나' = 전략 2를 들고 있는데 속슬 1차 신호가 오면 그 자리에서 팔고 속슬로 갈아탐(전략 1이 한 번 평균이 더 높으므로). 팔 때는 신호 뒤 그 종목이 처음 거래되는 4시간봉의 시가(밤이면 새벽 4시 프리장), 속슬도 그때 가격으로 삼. 전략 2를 두 종목 반반으로 하는 것도 봄.
합격: 무작위로 종목을 골라도 중간값이 전략 1만보다 낫고, 무작위의 3분의 2 이상이 전략 1만보다 나으며, 낙폭이 -50%보다 얕음.
결과: '가' 불합격(+593%/-50%, 속슬 신호 43번 중 24번 놓침, 무작위 중간 +264%). '나' 합격(+1,206%/-42%, 월 5.7번, 무작위 중간 +1,066%, 전략 1만 +618%보다 나음 96%). 새벽 신호를 아침 7시에 처리해도 +1,114%/-42%. 따로 짠 코드도 +1,206.1%로 같음.
주의: 전략 2가 보탠 몫은 2년에 1.79배인데 제일 좋은 3번을 빼면 0.89배, 2026 하반기는 0.81배."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy2"); from duo_mtm import *
def alt(T1, X, mode, k2=1, key="dv", use1=True, use2=True):
    """T1 = {거래번호: 매수 목록}, X = 전략 2 거래. 돌려줌: 거래 목록(d,e,a,r,st,s), 놓친 속슬 신호 수"""
    ev = ([(v[0][3], 0, 0., k) for k, v in T1.items()] if use1 else []) + ([(r.d, 1, -getattr(r, key), i) for i, r in enumerate(X.itertuples())] if use2 else []); ev.sort(); R = list(X.itertuples()); eq = 1.; op = []; out = []; miss = 0
    def fin(t):
        nonlocal eq
        for o in sorted([o for o in op if o[1] <= t], key=lambda o: o[1]): eq += o[2] * o[3]; op.remove(o); out.append(tuple(o))
    for d, st, _, i in ev:
        fin(d); one = any(o[4] == 1 for o in op); two = [o for o in op if o[4] == 2]
        if st == 0:
            if one or (two and mode == "가"): miss += 1; continue
            t2 = d
            for o in two:
                z = O_[o[5]]; i2 = min(z.index.searchsorted(d), len(z) - 1); t = max(z.index[i2], d); q = C[o[5]]; p0 = q.iloc[max(q.index.searchsorted(o[0], side="right") - 1, 0)]; x = z.iloc[i2] / p0 - 1 - FEE
                if o[1] > t: o[1], o[3] = t, x
                t2 = max(t2, o[1])
            fin(t2); sx = C["SOXL"]; late = t2 > d; pn = sx.iloc[sx.index.searchsorted(t2, side="right") - 1]
            for u in T1[i]:
                b, r = (max(u[3], t2), u[5]) if late else (u[3], u[5])
                if late and u[3] < t2: r = (1 + u[5] + FEE) * u[9] / pn - 1 - FEE
                if u[4] > b: op.append([b, u[4], eq * .5, r, 1, "SOXL"])
        elif not one and len(two) < k2 and R[i].s not in [o[5] for o in two]: op.append([d, R[i].e, eq / k2, R[i].r, 2, R[i].s])
    fin(pd.Timestamp("2030-01-01")); return pd.DataFrame(out, columns="d e a r st s".split()), eq, miss
def rep(n, D_, eq, miss):
    v = mtm(D_, C); w = v / v.cummax() - 1; y = v.resample("YE").last(); mo = v.resample("ME").last().pct_change().dropna(); a, b = D_[D_.st == 1], D_[D_.st == 2]; n1 = a.groupby("e").ngroups; f = lambda days: (lambda z: f"{(z.dropna() < 0).mean():.0%}")(v.shift(-6 * days) / v - 1)
    print(f"{n}: {eq - 1:+.0%} 낙폭 {w.min():.0%} ({w.idxmin():%y-%m-%d}) | 2025 {y.iloc[1] - 1:+.0%} 2026 {y.iloc[-1] / y.iloc[1] - 1:+.0%} | 월 {(n1 + len(b)) / 24:.1f}번 (속슬 {n1} 놓침 {miss}, 볼린저 {len(b)} 한 번 {b.r.mean() if len(b) else 0:+.2%}) | 마이너스 달 {(mo < 0).sum()}/{len(mo)} 최악 {mo.min():+.0%} | 아무 날 시작해 석 달 뒤 손실 {f(91)}, 여섯 달 {f(182)}")
if __name__ == "__main__":
    import duo_mtm; D, Z, F = full(); p1 = LL[0][1]
    with Pool(4) as p: X = table(Z, D, p, cap=5)
    X = X[X.d >= START].reset_index(drop=True); Y = morning(X, Z).sort_values(["d", "dv"], ascending=[True, False]).reset_index(drop=True); T1 = {}
    sx = pd.Series(np.asarray(p1.c), pd.DatetimeIndex(p1.e))
    for u in s1(): T1.setdefault(u[8], []).append((*u, sx[:u[3]].iloc[-1]))
    C = {"SOXL": pd.Series(np.asarray(p1.c), pd.DatetimeIndex(p1.e))}; C.update({s: (lambda b: pd.Series(b.c.values, b.index + pd.Timedelta(hours=4)))(bars(Z[s])) for s in X.s.unique()}); O_ = {s: bars(Z[s]).o for s in X.s.unique()}
    pd.to_pickle((T1, X, Y, C, O_), f"{SP}/bb/alt.pkl"); rep("전략 1만", *alt(T1, X, "가", use2=False)); rep("전략 2만", *alt(T1, X, "가", use1=False)); base = alt(T1, X, "가", use2=False)[1]
    for nm, T in (("제때", X), ("새벽은 아침 7시", Y)):
        for m in "가나":
            for k in (1, 2): rep(f"{nm} {m} 전략 2 {k}종목", *alt(T1, T, m, k))
    g = np.random.default_rng(2)
    for m in "가나":
        for k in (1, 2): w = np.array([alt(T1, X.assign(z=g.random(len(X))), m, k, key="z")[1] for _ in range(80)]); print(f"종목 무작위 80번 {m} {k}종목: 중간 {np.median(w) - 1:+.0%} 하위10% {np.quantile(w, .1) - 1:+.0%} 상위10% {np.quantile(w, .9) - 1:+.0%} 전략 1만보다 나음 {(w > base).mean():.0%}")
