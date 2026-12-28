"""boll_vol.py에서 합격한 '하락쏠림'(최근 5거래일 정규장 1시간봉 거래량 중 내린 봉의 몫이 0.59 이상)을 다시 확인(12/28). 결과 보기 전에 정함:
(1) 경계 0.55~0.63, 기간 3·5·7·10일 이웃이 같은 방향 (2) 거래량 없이 '내린 시간의 수'만 센 것보다 나아야 거래량이 도움을 준 것 (3) 무작위로 같은 수만큼 뽑은 것보다 나은 확률 95% 이상(같은 주끼리 묶어서) (4) 통장(속슬과 번갈아, 볼린저 3종목)에서 거르지 않은 것보다 무작위 중간값이 나음.
결과: (1) 이웃 모두 같은 방향 (2) 불합격: 거래량 없이 내린 시간 수만 세어도 거의 같음 (3) 99.6% (4) 1종목은 크게, 3종목은 조금 나음."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from boll_vol import *
def ds(a):
    s, z, ts = a; mi = z.index.hour * 60 + z.index.minute; r = z[(mi >= 570) & (mi < 960) & (z.v > 0)]; dn = r.c < r.c.shift(1); e = r.index + pd.Timedelta("1h"); O = {}
    for n in (3, 5, 7, 10): O[f"v{n}"] = (r.v.where(dn, 0.).rolling(7 * n).sum() / r.v.rolling(7 * n).sum()).values; O[f"n{n}"] = dn.astype(float).rolling(7 * n).mean().values
    j = e.searchsorted(pd.DatetimeIndex(ts), side="right") - 1; return pd.DataFrame({"s": s, "d": ts, **{k: v[j] for k, v in O.items()}})
if __name__ == "__main__":
    T, C = pd.read_pickle(f"{SP}/bb/vol.pkl"); D, Z, _ = full(); A = set(sorted(Z)[::2]); f = lambda z: f"{z.r.mean():+.2%}({len(z)}, 승{(z.r > 0).mean():.0%})"; g = np.random.default_rng(0)
    with Pool(4) as p:
        for K in T: T[K] = T[K].merge(pd.concat(p.map(ds, [(s, Z[s], list(q.d)) for s, q in T[K].groupby("s")], chunksize=8)), on=["s", "d"])
    pd.to_pickle(T, f"{SP}/bb/vol2.pkl")
    for K in (2.25, 2.5): X = T[K]; assert np.allclose(X.v5, X.하락쏠림); print(f"## {K}σ 경계별(5일):", " ".join(f"{c}이상 {f(X[X.v5 >= c])} 나머지 {X[X.v5 < c].r.mean():+.2%};" for c in (.53, .55, .57, .59, .61, .63)))
    X = T[2.5]; print("기간별(위 1/3 대 나머지):", " ".join(f"{n}일 {f(X[X[f'v{n}'] >= X[f'v{n}'].quantile(2 / 3)])} 나머지 {X[X[f'v{n}'] < X[f'v{n}'].quantile(2 / 3)].r.mean():+.2%};" for n in (3, 5, 7, 10))); print("거래량 없이 내린 시간 수만:", " ".join(f"{n}일 {f(X[X[f'n{n}'] >= X[f'n{n}'].quantile(2 / 3)])} 나머지 {X[X[f'n{n}'] < X[f'n{n}'].quantile(2 / 3)].r.mean():+.2%};" for n in (3, 5, 7, 10)))
    X["dif"] = X.v5 - X.n5; h = X.dif >= X.dif.quantile(2 / 3); print("거래량 몫 - 시간 몫(순수 거래량 효과) 위 1/3", f(X[h]), "나머지", f(X[~h]), "상관(거래량 몫, 시간 몫)", round(X.v5.corr(X.n5), 2))
    for K in (2.25, 2.5): X = T[K]; h = X.v5 >= .59; print(f"## {K}σ 0.59 이상:", desc(X[h]), "\n     나머지:", desc(X[~h]), "\n     해마다", {int(y): f"{v.mean():+.1%}({len(v)})" for y, v in X[h].groupby(X.d.dt.year).r}, "석 달", {str(q): f"{v.mean():+.1%}({len(v)})" for q, v in X[h].groupby(X.d.dt.to_period("Q")).r})
    X = T[2.5]; w = X.d.dt.to_period("W"); h = X.v5 >= .59; real = X[h].r.mean() - X[~h].r.mean(); U = w.unique(); S = {k: v for k, v in X.groupby(w)}; b = []
    for _ in range(2000): q = pd.concat([S[k] for k in g.choice(U, len(U))]); m = q.v5 >= .59; b.append(q[m].r.mean() - q[~m].r.mean())
    b = np.array(b); print("차이", f"{real:+.2%} 주 단위 다시 뽑기 90% 구간 {np.quantile(b, .05):+.2%}~{np.quantile(b, .95):+.2%} 0보다 클 확률 {(b > 0).mean():.1%}")
    from alt3k import altk, repk; T1, V, X2, C3, O_ = pd.read_pickle(f"{SP}/bb/alt3.pkl")
    for s in {s for K in T for s in T[K].s}:
        if s not in C3: b4 = bars(Z[s]); C3[s] = C[s]; O_[s] = b4.o
    base = altk(T1, X2.iloc[:0], "dv", C3, O_)[1]
    for n, K, c in (("거르지 않음 2.5σ", 2.5, 0), ("거름 2.5σ", 2.5, .59), ("거름 2.25σ", 2.25, .59), ("거름 2.25σ 0.57", 2.25, .57)):
        Y = T[K]; Y = Y[(Y.d >= "2024-12-24") & (Y.v5 >= c)].sort_values(["d", "dv"], ascending=[True, False]).reset_index(drop=True); Y = Y.assign(st=2, p=[C3[s].iloc[max(C3[s].index.searchsorted(d, side="right") - 1, 0)] for s, d in zip(Y.s, Y.d)])
        for k in (1, 3): TT, e = altk(T1, Y, "dv", C3, O_, k); repk(f"{n} {k}종목", TT, e, C3); q = np.sort(TT[TT.st == 2].r.values / k); w_ = np.array([altk(T1, Y.assign(z=g.random(len(Y))), "z", C3, O_, k)[1] for _ in range(20)]); print(f"     볼린저 몫 {np.prod(1 + q):.2f}배, 제일 좋은 3번 빼면 {np.prod(1 + q[:-3]):.2f}배 | 무작위 중간 {np.median(w_) - 1:+.0%} 하위10% {np.quantile(w_, .1) - 1:+.0%} 나음 {(w_ > base).mean():.0%}")
