"""12/28 사용자: "볼밴 하단을 터치했을때 보통 롱을 치잖아 그때 이평선의 방향도 같이 보면서 하라고". 볼린저 하단 신호 때 이평선이 오르는 중인지 내리는 중인지로 나눔.
바탕 = 4시간봉 20봉 하단 이탈, 평균·5일에 매도, 손절 -20%, 시총 100억 달러↑, 움직임 4%↑, 거래대금 3억 달러↑, 비용 0.2%. 2.5표준편차가 주, 흔히 쓰는 2.0과 2.25·2.75도.
방향 = 이평선이 5개 전보다 높으면 '오름'. 4시간봉 20(볼린저 가운데 선)·60·120, 일봉 20·50·200(전날까지). 신호 봉까지의 값만 씀.
합격(결과 보기 전): 2.5에서 좋은 방향이 반대보다 +1%p 이상, 종목 절반 A·B와 2024~25·2026 네 곳 모두 같은 방향, 2.0·2.25·2.75도 같은 방향, 신호가 25% 이상 남음. 그다음 통장에서 거르지 않은 것보다 무작위 중간값이 낫고 낙폭이 더 깊지 않아야 함.
결과: 이평선이 오를 때만 사는 쪽은 6개 모두 더 나쁨. 일봉 20일선 오름 +0.87%(167번 승 51%), 내림 +3.27%(159번 승 63%). 네 곳과 표준편차 이웃 모두 같은 방향인 것은 일봉 20일선(내림) 하나."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from boll_vol2 import *; from major_cap import at
M = ["4시간 20", "4시간 60", "4시간 120", "일봉 20", "일봉 50", "일봉 200"]
def slope(a):
    s, d, z, ts = a; b = bars(z); e = b.index + pd.Timedelta("4h"); c = b.c; F = {f"4시간 {n}": (lambda m: (m / m.shift(5) - 1).values)(c.rolling(n).mean()) for n in (20, 60, 120)}; G = {f"일봉 {n}": (lambda m: (m / m.shift(5) - 1))(d.c.rolling(n).mean()) for n in (20, 50, 200)}; R = []
    for t in ts: i = e.get_loc(t); k = d.index.searchsorted(t.normalize()) - 1; R.append((s, t, *(F[x][i] for x in M[:3]), *(G[x].iloc[k] for x in M[3:])))
    return pd.DataFrame(R, columns=["s", "d"] + M)
if __name__ == "__main__":
    D, Z, _ = full(); A = set(sorted(Z)[::2]); P = pd.read_pickle(f"{SP}/bb/capall.pkl"); P.update({k: v for k, v in pd.read_pickle(f"{SP}/bb/cap.pkl")[1].items() if v is not None}); T = {}
    with Pool(4) as p:
        for K in (2.0, 2.25, 2.5, 2.75):
            Y = table(Z, D, p, cap=5, K=K).drop(columns="path"); L = [(s, list(q.d)) for s, q in Y.groupby("s")]; Y = Y.merge(pd.concat(p.map(slope, [(s, D[s], Z[s], t) for s, t in L], chunksize=8)), on=["s", "d"]).merge(pd.concat(p.map(ds, [(s, Z[s], t) for s, t in L], chunksize=8)), on=["s", "d"]); Y["cap"] = [at(s, t, P, D) for s, t in zip(Y.s, Y.d)]; T[K] = Y
    pd.to_pickle(T, f"{SP}/bb/ma.pkl"); f = lambda x: f"{x.r.mean():+.2%}({len(x)}, 승{(x.r > 0).mean():.0%})" if len(x) else "없음"; X = T[2.5]; X = X[X.cap >= 1e10]; a = X.s.isin(A); print("바탕 100억↑ 2.5", f(X), "빈 값", int(X[M].isna().any(axis=1).sum()))
    for k in M:
        u = X[k] > 0; print(f"\n[{k}] 오름 {f(X[u])} 내림 {f(X[~u])}"); g = lambda m: f"오름 {f(X[m & u])} 내림 {f(X[m & ~u])}"; print("   A", g(a), "| B", g(~a), "\n   24~25", g(X.d < "2026"), "| 26", g(X.d >= "2026"), "\n  ", " | ".join(f"{K}σ 오름 {f(y[y[k] > 0])} 내림 {f(y[y[k] <= 0])}" for K in (2.0, 2.25, 2.75) for y in [T[K][T[K].cap >= 1e10]])); v = X.v5 >= .59; print("   거래량으로 추린 것 안에서", f"오름 {f(X[v & u])} 내림 {f(X[v & ~u])}")
