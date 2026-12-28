"""boll_ma.py에 이어(12/28). 합격한 것은 '일봉 20일선이 내리는 중' 하나(사용자 예상과 반대 방향). 결과 보기 전 정함:
(가) 이평선 6개 x 방향 2개를 본 것을 감안해 같은 주 안에서 섞었을 때 우연 확률 5% 아래 (나) 기울기를 셋으로(가파른 내림·완만·오름, 경계는 종목 절반 A에서) 나눠 '가파르게 내릴 때는 피하라'가 맞는지 A·B로 확인
(다) 통장(속슬과 번갈아 3종목): 오름만·내림만·거르지 않음을 거래량 거름이 있을 때와 없을 때 비교. 거르지 않은 것보다 무작위 중간값이 낫고 낙폭이 3%p 넘게 깊지 않으면 합격.
결과: (가) 불합격(우연 확률 24%). (나) 기대와 반대로 가파르게 내릴 때가 제일 좋음: +5.52%, 완만 -0.54%, 오름 쪽 +1.17%. (다) 오름만 +534%/-37%, 내림만 +645%/-39%, 거르지 않음 +672%/-40%, 거래량만 +870%/-36%."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from boll_ma import *; from alt3k import altk, repk
if __name__ == "__main__":
    T = pd.read_pickle(f"{SP}/bb/ma.pkl"); D, Z, _ = full(); A = set(sorted(Z)[::2]); X = T[2.5]; X = X[X.cap >= 1e10].reset_index(drop=True); a = X.s.isin(A); f = lambda x: f"{x.r.mean():+.2%}({len(x)}, 승{(x.r > 0).mean():.0%})" if len(x) else "없음"; g = np.random.default_rng(2)
    U = (X[M].values > 0); r = X.r.values; w = X.d.dt.to_period("W").astype(str).values; best = lambda U: max(abs(r[U[:, j]].mean() - r[~U[:, j]].mean()) for j in range(6)); idx = [np.flatnonzero(w == u) for u in np.unique(w)]; real = abs(r[U[:, 3]].mean() - r[~U[:, 3]].mean()); H = []
    for _ in range(3000):
        o = np.arange(len(r))
        for i in idx: o[i] = g.permutation(i)
        H.append(best(U[o]))
    print("(가) 일봉 20 차이", f"{real:+.2%} 섞었을 때 6개 중 최고 중간 {np.median(H):.2%} 95% {np.quantile(H, .95):.2%} 우연 확률 {(np.array(H) >= real).mean():.1%}")
    for k in ("4시간 20", "일봉 20", "일봉 50"):
        q = X[a][k].quantile([1 / 3, 2 / 3]).values; h = np.digitize(X[k], q); print(f"(나) {k} 기울기 경계 {q[0]:+.1%} {q[1]:+.1%}:", " | ".join(f"{n} 가파른 내림 {f(X[m & (h == 0)])} 중간 {f(X[m & (h == 1)])} 오름 쪽 {f(X[m & (h == 2)])}" for n, m in (("전체", a | ~a), ("A", a), ("B", ~a))))
    T1, V, X2, C, O_ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); base = altk(T1, X2.iloc[:0], "dv", C, O_)[1]; X = X[X.d >= "2024-12-24"]; dn = X["일봉 20"] <= 0; v = X.v5 >= .59
    for n, m in (("거르지 않음", dn | ~dn), ("20일선 오름만", ~dn), ("20일선 내림만", dn), ("거래량만", v), ("거래량 + 오름", v & ~dn), ("거래량 + 내림", v & dn), ("거래량 또는 내림", v | dn)):
        y = X[m].sort_values(["d", "dv"], ascending=[True, False]).reset_index(drop=True); y = y.assign(st=2, p=[C[s].iloc[max(C[s].index.searchsorted(d, side="right") - 1, 0)] for s, d in zip(y.s, y.d)]); TT, e = altk(T1, y, "dv", C, O_, 3); repk(f"(다) {n}: 신호 {f(y)}", TT, e, C); z = np.array([altk(T1, y.assign(z=g.random(len(y))), "z", C, O_, 3)[1] for _ in range(20)]); b = np.sort(TT[TT.st == 2].r.values / 3); print(f"     무작위 중간 {np.median(z) - 1:+.0%} 하위10% {np.quantile(z, .1) - 1:+.0%} 전략 1만보다 나음 {(z > base).mean():.0%} | 볼린저 몫 {np.prod(1 + b):.2f}배 좋은 3번 빼면 {np.prod(1 + b[:-3]):.2f}배")
