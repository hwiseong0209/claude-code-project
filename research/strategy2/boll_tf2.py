"""boll_tf.py에 이어(12/28). (1) 2시간봉 3표준편차+거래량(43번 +3.51% 승 84%)이 우연인지: 이웃(2.75·3.25, 거래량 경계 .55·.57·.61)과 좋은 3번 뺀 값, 4시간봉 신호와 겹치는 정도 (2) 4시간봉 2.5와 2시간봉 3.0을 둘 다 쓰면(먼저 온 것) 통장이 나아지나 (3) 15·30분봉(정규장, 2026-10~12 두 달 반뿐).
합격(결과 보기 전): (1) 이웃이 모두 +2% 이상, 좋은 3번 빼도 +2% 이상, 100억 미만 플러스 (2) 무작위 중간값이 4시간봉만(+873%)보다 높고 낙폭이 3%p 넘게 깊지 않으며 횟수가 늘면 같이 쓸 만함 (3)은 기간이 짧아 참고만.
결과: (1) 아깝게 불합격: 이웃 여섯 중 거래량 .55만 +1.99%로 기준 2%에 못 미침, 나머지 +2.8~4.3%. 좋은 3번 빼면 +2.62%, 주 t 2.5, 100억 미만 +2.12%(41번 승 63%). 4시간봉 신호와 47% 겹침. (2) 합격: 둘 다 쓰면 무작위 중간 +988%(4시간봉만 +880%), 낙폭 -36% 같음, 월 4.8번(4.1번). (3) 15분 2.5+거래량 +1.59%(128번, 0.6일), 30분 +2.10%(39), 같은 기간 4시간봉 +7.84%(25).
주의: 2시간 3.0은 봉 6개 x 조건 4개를 보고 고른 값이라 실제는 더 낮을 수 있음. boll_tf_fit.py 검사에서 4개 중 1개만 통과해 채택하지 않음."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from boll_tf import *
def two(a):
    s, d, z0 = a; z, e = clean(z0, d); b, te = frame(z, e, d, "2시간"); f = prep(d, b); c = b.c.values; m = b.c.rolling(20).mean().values; sd = b.c.rolling(20).std(ddof=0).values; ok = ((f.dv >= 3e8) & (f.mv >= .04) & (f.n >= 250)).values & (c >= 5) & (te >= pd.Timestamp("2024-02-10")); ok[:20] = False; ok[-1] = False; R = []
    for K in (2.75, 3., 3.25):
        last = -1
        for i in np.flatnonzero(ok & (c < m - K * sd)):
            if i > last: r, w, j = sim(b, b, te, i, 1, c[i], False, m); last = j; R.append((s, K, te[i], te[j], c[i], r, w))
    X = pd.DataFrame(R, columns="s K d e p r w".split()); return X.merge(ds((s, z0, list(X.d.unique())))[["s", "d", "v5"]], on=["s", "d"]) if len(X) else X.assign(v5=0.)
def fine(a):
    s, d, z0, q = a; R = []
    for n in (15, 30):
        b = q if n == 15 else q.groupby(q.index.floor("30min")).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")); te = b.index + pd.Timedelta(f"{n}min"); f = prep(d, b); c = b.c.values; m = b.c.rolling(20).mean().values; sd = b.c.rolling(20).std(ddof=0).values; ok = ((f.dv >= 3e8) & (f.mv >= .04) & (f.n >= 250)).values & (c >= 5); ok[:20] = False; ok[-1] = False
        for K in (2., 2.5, 3.):
            last = -1
            for i in np.flatnonzero(ok & (c < m - K * sd)):
                if i > last: r, w, j = sim(b, b, te, i, 1, c[i], False, m); last = j; R.append((s, n, K, te[i], te[j], c[i], r, w))
    X = pd.DataFrame(R, columns="s tf K d e p r w".split()); return X.merge(ds((s, z0, list(X.d.unique())))[["s", "d", "v5"]], on=["s", "d"]) if len(X) else X.assign(v5=0.)
if __name__ == "__main__":
    D, Z, _ = full(); P = pd.read_pickle(f"{SP}/bb/capall.pkl"); P.update({k: v for k, v in pd.read_pickle(f"{SP}/bb/cap.pkl")[1].items() if v is not None}); M15 = pd.read_pickle(f"{SP}/bb/m15.pkl"); X = pd.read_pickle(f"{SP}/bb/tf.pkl")
    with Pool(4) as pool: Y = pd.concat([x for x in pool.map(two, [(s, D[s], Z[s]) for s in Z], chunksize=6) if len(x)]); W = pd.concat([x for x in pool.map(fine, [(s, D[s], Z[s], M15[s]) for s in Z if s in M15], chunksize=6) if len(x)])
    for A in (Y, W): A["cap"] = [at(s, t, P, D) for s, t in zip(A.s, A.d)]; A["h"] = (A.e - A.d).dt.total_seconds() / 86400
    B = Y[Y.cap >= 1e10]; print("(1) 2시간봉 이웃:", " | ".join(f"{K}σ {c} {f(B[(B.K == K) & (B.v5 >= c)])}" for K, c in ((2.75, .59), (3., .55), (3., .57), (3., .59), (3., .61), (3.25, .59))))
    a = B[(B.K == 3.) & (B.v5 >= .59)]; x4 = X[(X.tf == "4시간") & (X.K == 2.5) & (X.cap >= 1e10) & (X.v5 >= .59)]; ov = [((x4.s == r.s) & (x4.d <= r.e) & (x4.e >= r.d)).any() for r in a.itertuples()]; wk = a.groupby(a.d.dt.to_period("W")).r.mean(); print(f"좋은 3번 빼면 {np.sort(a.r)[:-3].mean():+.2%} 주 t {wk.mean() / wk.std() * len(wk) ** .5:.1f}({len(wk)}주) 4시간봉 신호와 겹침 {np.mean(ov):.0%} 안 겹친 것 {f(a[~np.array(ov)])}")
    T1, _, X2, C0, O0 = pd.read_pickle(f"{SP}/bb/alt3.pkl"); C, O_ = {"SOXL": C0["SOXL"]}, {}; g = np.random.default_rng(6)
    for s in {*X.s.unique(), *Y.s.unique()}: z, _ = clean(Z[s], D[s]); C[s] = pd.Series(z.c.values, z.index + pd.Timedelta("1h")); O_[s] = z.o
    k = ["s", "d", "e", "p", "r", "w", "v5", "cap", "h"]; dv = X.drop_duplicates(["s", "d"]).set_index(["s", "d"]).dv
    for n, Q in (("4시간봉 2.5만", x4[k]), ("2시간봉 3.0만", a[k]), ("둘 다", pd.concat([x4[k], a[k]]))):
        y = Q[Q.d >= "2024-12-24"].sort_values("d").drop_duplicates(["s", "d"]).assign(st=2).reset_index(drop=True); y["z"] = 0.; w = np.array([altk(T1, y.assign(z=g.random(len(y))), "z", C, O_, 3)[1] for _ in range(25)]); repk(f"(2) {n}", *altk(T1, y, "z", C, O_, 3), C); print(f"     무작위 중간 {np.median(w) - 1:+.0%} 하위10% {np.quantile(w, .1) - 1:+.0%}")
    F = W[W.cap >= 1e10]; print("(3) 2026-10~12:", " | ".join(f"{n}분 {K}σ{' 거래량' if v else ''} {f(q)} 보유 {q.h.mean():.1f}일" for n in (15, 30) for K in (2., 2.5, 3.) for v in (0, 1) for q in [F[(F.tf == n) & (F.K == K) & ((F.v5 >= .59) | (not v))]])); q = x4[x4.d >= "2026-10"]; print("같은 기간 4시간봉 2.5 거래량", f(q))
