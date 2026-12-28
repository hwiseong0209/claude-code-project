"""하락쏠림 거름의 마지막 확인(12/28). 결과 보기 전에 정함:
(가) 거래량 특징 7개 x 세 묶음에서 골랐으니, 같은 주 안에서 값을 섞어 '21칸 중 제일 좋은 차이'가 우연히 이만큼 나올 확률을 잼. 5% 아래면 합격.
(나) 고를 때 안 쓴 신호(하루 움직임 3~4%인 덜 출렁이는 종목)에서도 거른 쪽이 나으면 합격.
(다) 거래량 없이 내린 시간 수만 센 것(5일 0.59 이상과 같은 수만큼)과 한 통장에서 비교. 거래량 쪽이 낫지 않으면 '거래량 덕'이라고 말하지 않음.
(라) 새벽 신호를 아침 7시에 처리해도 거르지 않은 것보다 무작위 중간값이 나아야 합격. 1·2·3종목.
(마) 하락쏠림을 다른 코드로 다시 계산해 같은지.
결과: (가) 우연 확률 1.1% 합격 (나) +0.74% 대 +0.31% 같은 방향이나 작음 (다) 거래량 덕이라고 말할 수 없음(내린 시간 수만 205번 +4.12%) (라) 아침 7시 무작위 중간: 1종목 +1,298% 대 +913%, 2종목 +851% 대 +796%, 3종목 +852% 대 +894%(불합격) (마) 같음.
3종목 제때: 거름 +1,177%/-35% 월 5.8번 마이너스 달 3번, 거르지 않음 +1,161%/-40% 월 10.2번 마이너스 달 7번."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from boll_vol2 import *; from alt3k import altk, repk; from duo import morning
def again(z, t):
    """하락쏠림을 한 줄씩 다시 셈"""
    h = [(i, c, v) for i, c, v in zip(z.index, z.c, z.v) if (i.hour, i.minute) >= (9, 30) and i.hour < 16 and v > 0 and i + pd.Timedelta("1h") <= t][-36:]; return sum(v for (_, a, _), (_, c, v) in zip(h, h[1:]) if c < a) / sum(v for _, _, v in h[1:])
if __name__ == "__main__":
    T = pd.read_pickle(f"{SP}/bb/vol2.pkl"); D, Z, _ = full(); g = np.random.default_rng(1); X = T[2.5]; f = lambda z: f"{z.r.mean():+.2%}({len(z)}, 승{(z.r > 0).mean():.0%})"
    q = X.sample(60, random_state=1); print("(마) 다시 계산 60개 최대 차이", max(abs(again(Z[r.s], r.d) - r.v5) for r in q.itertuples()))
    G = np.stack([np.digitize(X[k], X[k].quantile([1 / 3, 2 / 3])) for k in F], 1); w = X.d.dt.to_period("W").astype(str).values; r = X.r.values; best = lambda G: max(r[G[:, j] == b].mean() - r[G[:, j] != b].mean() for j in range(G.shape[1]) for b in range(3)); idx = [np.flatnonzero(w == u) for u in np.unique(w)]; real = best(G); P = []
    for _ in range(2000):
        o = np.arange(len(r))
        for i in idx: o[i] = g.permutation(i)
        P.append(best(G[o]))
    print("(가) 제일 좋은 차이", f"{real:+.2%}", "섞었을 때 중간", f"{np.median(P):+.2%} 95% {np.quantile(P, .95):+.2%}", "우연 확률", f"{(np.array(P) >= real).mean():.1%}")
    with Pool(4) as p:
        N = table(Z, D, p, cap=5, m=.03).drop(columns="path"); N = N[N.mv < .04]; N = N.merge(pd.concat(p.map(ds, [(s, Z[s], list(u.d)) for s, u in N.groupby("s")], chunksize=8)), on=["s", "d"])
    h = N.v5 >= .59; print("(나) 움직임 3~4% 종목: 거른 것", f(N[h]), "나머지", f(N[~h]), "| 해마다 거른 것", {int(y): f"{v.mean():+.1%}({len(v)})" for y, v in N[h].groupby(N.d.dt.year).r})
    T1, V, X2, C3, O_ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); base = altk(T1, X2.iloc[:0], "dv", C3, O_)[1]; X = X[X.d >= "2024-12-24"]; cut = np.sort(X.n5.values)[::-1][(X.v5 >= .59).sum() - 1]
    J = [("거르지 않음", X), ("거래량 하락쏠림 0.59", X[X.v5 >= .59]), (f"내린 시간 수만 {cut:.2f}", X[X.n5 >= cut]), ("둘 다", X[(X.v5 >= .59) & (X.n5 >= cut)])]; print("신호 수", {n: f(y) for n, y in J})
    for tm in ("제때", "아침 7시"):
        for n, Y in J:
            if tm != "제때" and n == "둘 다": continue
            Y = Y.sort_values(["d", "dv"], ascending=[True, False]).reset_index(drop=True); Y = Y if tm == "제때" else morning(Y, Z).sort_values(["d", "dv"], ascending=[True, False]).reset_index(drop=True); Y = Y.assign(st=2, p=[C3[s].iloc[max(C3[s].index.searchsorted(d, side="right") - 1, 0)] for s, d in zip(Y.s, Y.d)])
            for k in (1, 2, 3): TT, e = altk(T1, Y, "dv", C3, O_, k); repk(f"{tm} {n} {k}종목", TT, e, C3); b = np.sort(TT[TT.st == 2].r.values / k); u = np.array([altk(T1, Y.assign(z=g.random(len(Y))), "z", C3, O_, k)[1] for _ in range(16)]); print(f"     볼린저 몫 {np.prod(1 + b):.2f}배, 3번 빼면 {np.prod(1 + b[:-3]):.2f}배 | 무작위 중간 {np.median(u) - 1:+.0%} 하위10% {np.quantile(u, .1) - 1:+.0%} 나음 {(u > base).mean():.0%}")
