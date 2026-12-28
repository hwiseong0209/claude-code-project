"""boll_ma2.py에 이어 세 번째 확인(12/28): '일봉 20일선이 5일 동안 2.3% 넘게 내려간 중(가파른 내림)'에 볼린저 하단이면 산다. 경계 -2.3%는 종목 절반 A의 아래 3분의 1에서 나온 값.
결과 보기 전 정함: (가) 이평선 6개 x 셋으로 나눈 묶음 18칸을 본 것을 감안한 우연 확률 5% 아래 (나) 경계 -1~-4% 이웃과 2.0·2.25·2.75표준편차에서 나머지보다 나음 (다) 2024~25·2026 모두 나음 (라) 통장에서 무작위 중간값이 '거래량만'(+865%)보다 낫고 낙폭이 3%p 넘게 깊지 않음. 거래량과 같이 쓰는 것도 봄.
결과: (가)(나)(다) 합격: 106번 승 73% +5.52%, 나머지 +0.36%, 우연 확률 2.8%. (라) 불합격: 가파른 내림만 +689%/-39%, 거래량+가파른 내림 +694%/-36%, 거래량만 +870%/-36%. '거래량 또는 가파른 내림'은 +866%/-39%로 비슷."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from boll_ma import *; from alt3k import altk, repk
if __name__ == "__main__":
    T = pd.read_pickle(f"{SP}/bb/ma.pkl"); D, Z, _ = full(); A = set(sorted(Z)[::2]); X = T[2.5]; X = X[X.cap >= 1e10].reset_index(drop=True); a = X.s.isin(A); f = lambda x: f"{x.r.mean():+.2%}({len(x)}, 승{(x.r > 0).mean():.0%})" if len(x) else "없음"; g = np.random.default_rng(3); r = X.r.values; w = X.d.dt.to_period("W").astype(str).values
    G = np.stack([np.digitize(X[k], X[a][k].quantile([1 / 3, 2 / 3]).values) for k in M], 1); best = lambda G: max(r[G[:, j] == b].mean() - r[G[:, j] != b].mean() for j in range(6) for b in range(3)); idx = [np.flatnonzero(w == u) for u in np.unique(w)]; k0 = G[:, 3] == 0; real = r[k0].mean() - r[~k0].mean(); H = []
    for _ in range(2500):
        o = np.arange(len(r))
        for i in idx: o[i] = g.permutation(i)
        H.append(best(G[o]))
    print("(가) 차이", f"{real:+.2%} 섞었을 때 18칸 최고 중간 {np.median(H):.2%} 95% {np.quantile(H, .95):.2%} 우연 확률 {(np.array(H) >= real).mean():.1%}")
    print("(나)", " | ".join(f"{c:.0%} 아래 {f(X[X['일봉 20'] <= c])} 나머지 {X.r[X['일봉 20'] > c].mean():+.2%}" for c in (-.01, -.015, -.023, -.03, -.04))); print("    ", " | ".join(f"{K}σ {f(y[y['일봉 20'] <= -.023])} 나머지 {f(y[y['일봉 20'] > -.023])}" for K in (2.0, 2.25, 2.75) for y in [T[K][T[K].cap >= 1e10]]))
    s_ = X["일봉 20"] <= -.023; print("(다)", " | ".join(f"{n} {f(X[m & s_])} 나머지 {f(X[m & ~s_])}" for n, m in (("24~25", X.d < "2026"), ("26", X.d >= "2026")))); v = X.v5 >= .59; print("거래량 조건과 겹침", f"둘 다 {f(X[s_ & v])} 가파른 내림만 {f(X[s_ & ~v])} 거래량만 {f(X[~s_ & v])} 둘 다 아님 {f(X[~s_ & ~v])}"); wk_ = X[s_].groupby(X.d.dt.to_period("W")).r.mean(); print("가파른 내림이 나온 주", len(wk_), "주 평균", f"{wk_.mean():+.2%} t {wk_.mean() / wk_.std() * len(wk_) ** .5:.1f}", "신호 많은 날", X[s_].groupby(X.d.dt.date).size().sort_values(ascending=False).head(6).to_dict())
    T1, V, X2, C, O_ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); base = altk(T1, X2.iloc[:0], "dv", C, O_)[1]; q = X.d >= "2024-12-24"
    for n, m in (("거래량만", v), ("가파른 내림만", s_), ("거래량 + 가파른 내림", v & s_), ("거래량 또는 가파른 내림", v | s_)):
        y = X[m & q].sort_values(["d", "dv"], ascending=[True, False]).reset_index(drop=True); y = y.assign(st=2, p=[C[s].iloc[max(C[s].index.searchsorted(d, side="right") - 1, 0)] for s, d in zip(y.s, y.d)]); TT, e = altk(T1, y, "dv", C, O_, 3); repk(f"(라) {n}: 신호 {f(y)}", TT, e, C); z = np.array([altk(T1, y.assign(z=g.random(len(y))), "z", C, O_, 3)[1] for _ in range(25)]); b = np.sort(TT[TT.st == 2].r.values / 3); print(f"     무작위 중간 {np.median(z) - 1:+.0%} 하위10% {np.quantile(z, .1) - 1:+.0%} 나음 {(z > base).mean():.0%} | 볼린저 몫 {np.prod(1 + b):.2f}배 좋은 3번 빼면 {np.prod(1 + b[:-3]):.2f}배")
