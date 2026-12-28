"""전략 1 + 전략 2 한 통장(12/28), 채운 종목까지 넣은 전체 목록(boll_full.py)과 들고 있는 동안의 평가손실까지 넣은 낙폭. 방법은 duo.py의 '다'(자리 둘, 전략 2는 한 자리까지) 하나로 정해 놓고 봄.
4시간봉 종가마다 계좌 값을 매김. 멈춤 장치 = 전략 2 거래만 이어 붙인 값이 고점에서 50% 빠지면 전략 2를 멈춤.
결과: 전략 1만 +618%/-36%(월 1.8번), 둘 같이 +948%/-37%(월 6.1번), 새벽을 아침 7시에 처리하면 +872%/-36%. 그러나 종목을 무작위로 고르면 중간 +632%, 전략 1만보다 나은 비율 53% -> 전략 2를 보태서 나아졌다고 말하기 어려움. 아침 처리에서는 4번 만에 50% 멈춤에 걸림(2025년 1월)."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy2"); from duo import *; from boll_full import full; from add_under30 import L as LL
def mtm(done, C):
    g = pd.date_range(START, "2026-12-25", freq="4h"); v = np.ones(len(g))
    for x in done.itertuples():
        q = C[x.s].reindex(g, method="ffill").values; i, j = g.searchsorted(x.d), g.searchsorted(x.e); h = np.arange(i, min(j, len(g))); v[h] += x.a * (q[h] / q[i] - 1); v[j:] += x.a * x.r
    return pd.Series(v, g)
def stop50(T, L=.5):
    e = pk = 1.
    for i, r in enumerate(T.sort_values("e").r):
        e *= 1 + r; pk = max(pk, e)
        if e / pk - 1 <= -L: return i + 1
    return None
if __name__ == "__main__":
    D, Z, F = full(); p1 = LL[0][1]
    with Pool(4) as p: X = table(Z, D, p, cap=5)
    X = X[X.d >= START]; Y = morning(X, Z).sort_values(["d", "dv"], ascending=[True, False]); U1 = s1(); A = lambda T: [(r.s, 2, 1, r.d, r.e, r.r, None, r.dv, i) for i, r in enumerate(T.itertuples())]
    C = {"SOXL": pd.Series(np.asarray(p1.c), pd.DatetimeIndex(p1.e))}; C.update({s: (lambda b: pd.Series(b.c.values, b.index + pd.Timedelta(hours=4)))(bars(Z[s])) for s in X.s.unique()}); print("신호", len(X), f"{X.r.mean():+.2%} | 새벽을 7시에 {Y.r.mean():+.2%}")
    for n, T in (("제때", X), ("새벽은 아침 7시", Y)):
        for m in ("1", "2", "다"):
            if m != "다" and n != "제때": continue
            c, d = sim(U1, A(T), m); v = mtm(d, C); w = v / v.cummax() - 1; t = w.idxmin(); y = v.resample("YE").last(); mo = v.resample("ME").last().pct_change().dropna(); q = d[d.st == 2]; n1 = d[d.st == 1].groupby("e").ngroups
            print(f"{n} {dict(zip('12다', ('전략 1만', '전략 2만', '둘 같이')))[m]}: {c.iloc[-1] - 1:+.0%} 평가손실 넣은 낙폭 {w.min():.0%} ({t:%y-%m-%d}) | 2025 {y.iloc[1] - 1:+.0%} 2026 {y.iloc[-1] / y.iloc[1] - 1:+.0%} | 월 {(n1 + len(q)) / 24:.1f}번(속슬 {n1}, 볼린저 {len(q)}) 마이너스 달 {(mo < 0).sum()}/{len(mo)} 최악 달 {mo.min():+.0%}")
            if m == "다": e = (1 + q.sort_values("e").r).cumprod(); print(f"   전략 2 거래: 한 번 {q.r.mean():+.2%} 승 {(q.r > 0).mean():.0%} 보유 {((q.e - q.d).dt.total_seconds() / 86400).mean():.1f}일 이어 붙인 낙폭 {(e / e.cummax().clip(lower=1) - 1).min():.0%} 멈춤 {stop50(q)} | 해마다", {int(k): f"{a.mean():+.1%}({len(a)})" for k, a in q.groupby(q.d.dt.year).r}); print("   많이 산 종목", q.s.value_counts().head(10).to_dict()); print("   최근 8번", [(a.s, f"{a.d:%m-%d}", f"{a.r:+.1%}") for a in q.sort_values("d").tail(8).itertuples()])
    rng = np.random.default_rng(1); W = [sim(U1, A(X.assign(dv=rng.random(len(X)))), "다")[0].iloc[-1] - 1 for _ in range(60)]; print("종목 무작위 60번: 중간", f"{np.median(W):+.0%} 하위10% {np.quantile(W, .1):+.0%} 전략 1만보다 나은 비율 {np.mean(np.array(W) > sim(U1, [], '1')[0].iloc[-1] - 1):.0%}")
