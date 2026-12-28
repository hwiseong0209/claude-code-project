"""12/28 사용자: "전략 2를 우연이 아니게끔 다듬어야해". 수익을 보고 고른 경계(2.5, .59)를 없애고 '공포 점수' 하나로 바꿈.
점수 = 네 가지 순위의 단순 평균(가중치 없음): 깊이(20봉 평균에서 몇 표준편차 아래), 내리는 시간에 몰린 거래량(5일), 일봉 20일선이 5일 동안 내린 정도, 5일 하락폭 ÷ 평소 움직임.
순위는 그때까지 나온 모든 종목의 '4시간봉 종가가 2표준편차 하단 밖' 봉들과만 비교(미래 안 봄, 처음 300개는 준비 기간). 점수가 높은 것부터 사되 경계는 수익이 아니라 횟수로 정함: 100억 달러↑에서 지금 규칙과 비슷한 약 100번(3년)이 되는 값. 매도는 그대로(가운데 선·5일·-20%), 비용 0.2%.
합격(결과 보기 전, 다섯 개 모두): (1) 100억 달러↑ 한 번 +3% 이상이고 점수 낮은 나머지보다 +2%p 이상 (2) 종목 절반 A·B, 24~25·26, 100억 미만 다섯 곳 모두 나머지보다 나음 (3) 점수를 다섯 칸으로 나누면 위로 갈수록 좋아짐(순위 상관 .7 이상) (4) 우연 확률 5% 아래: 신호 날짜를 통째로 밀어 만든 가짜 신호 1,000번과 앞으로 15봉 수익을 비교 (5) 네 가지 중 어느 하나를 빼도 +2%p 이상 나음. 통장은 지금 규칙(무작위 중간 +873%)보다 나아야 바꿈.
주의: 거래량과 20일선은 이 자료에서 이미 좋았던 것을 알고 넣음. 덜 움직이는 종목(2.5~4%)은 따로 적음.
결과: 신호 다섯 가지 모두 합격. (1) +5.43%(100번 승 76%), 나머지 +0.59% (2) 다섯 곳 모두 나음, 단 2025년은 16번 +0.97%로 약함 (3) 다섯 칸 -0.3 → -0.5 → +0.1 → +1.2 → +5.0%, 상관 .90 (4) 1,000번 중 0번 (5) 하나씩 빼도 +4.5~6.4%. 100억 미만 +6.07%(94번), 덜 움직이는 종목 +1.80%(263번, 나머지 +0.38%). 준비 기간 때문에 실제 점수는 2025-02부터.
통장은 불합격: 무작위 중간 +692%/-37%(옛 규칙 +873%/-36%, 전략 1만 +618%/-36%)."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from boll_double import *; from alt3k import altk, repk; from bisect import bisect_right, insort
F4 = ["깊이", "거래량", "20일선", "낙폭"]
def pick(a):
    s, d, z0 = a; z, e = clean(z0, d); b = bars(z); te = b.index + pd.Timedelta("4h"); f = prep(d, b); c = b.c.values; m = b.c.rolling(20).mean().values; sd = b.c.rolling(20).std(ddof=0).values; ok = ((f.dv >= 3e8) & (f.mv >= .025) & (f.n >= 250)).values & (c >= 5) & (te >= pd.Timestamp("2024-02-10")); ok[:20] = False; ok[-1] = False
    ma = d.c.rolling(20).mean(); sl = (ma / ma.shift(5) - 1).shift(1).reindex(b.index.normalize(), method="ffill").values; c5 = d.c.shift(5).reindex(b.index.normalize(), method="ffill").values; R = []
    for i in np.flatnonzero(ok & (c < m - 2 * sd)): r, w, j = sim(b, b, te, i, 1, c[i], False, m); R.append((s, i, te[i], te[j], c[i], r, w, f.mv.values[i], f.dv.values[i], (m[i] - c[i]) / sd[i], -sl[i], -(c[i] / c5[i] - 1) / f.mv.values[i]))
    X = pd.DataFrame(R, columns="s i d e p r w mv dv 깊이 20일선 낙폭".split()); X = X.merge(ds((s, z0, list(X.d.unique())))[["s", "d", "v5"]], on=["s", "d"]).rename(columns={"v5": "거래량"}) if len(X) else X; n = min(len(c), 10**6); return X, s, pd.Series(c, te), ok
def score(X, use=F4, warm=300):
    X = X.sort_values(["d", "s"]).reset_index(drop=True); L = {k: [] for k in use}; O = np.full(len(X), np.nan); V = X[use].values; day = X.d.values; i = 0
    while i < len(X):
        j = i
        while j < len(X) and day[j] == day[i]: j += 1
        for q in range(i, j):
            for k, y in zip(use, V[q]): insort(L[k], y)
        if i >= warm:
            for q in range(i, j): O[q] = np.mean([bisect_right(L[k], y) / len(L[k]) for k, y in zip(use, V[q])])
        i = j
    return X.assign(점수=O)
def once(X):
    """한 종목은 하나씩만: 들고 있는 동안 나온 신호는 버림"""
    X = X.sort_values(["s", "d"]); keep = []; last = {}
    for r in X.itertuples():
        if r.d >= last.get(r.s, pd.Timestamp(0)): keep.append(r.Index); last[r.s] = r.e
    return X.loc[keep]
def cut(X, n=100):
    B = X[(X.mv >= .04) & (X.cap >= 1e10)]; lo, hi = 0., 1.
    for _ in range(14): t = (lo + hi) / 2; lo, hi = (t, hi) if len(once(B[B.점수 >= t])) > n else (lo, t)
    return hi
if __name__ == "__main__":
    D, Z, _ = full(); P = pd.read_pickle(f"{SP}/bb/capall.pkl"); P.update({k: v for k, v in pd.read_pickle(f"{SP}/bb/cap.pkl")[1].items() if v is not None}); half = set(sorted(Z)[::2])
    with Pool(4) as pool: Q = pool.map(pick, [(s, D[s], Z[s]) for s in Z], chunksize=6)
    X = pd.concat([q[0] for q in Q if len(q[0])]).dropna(subset=F4).reset_index(drop=True); u = X[["s", "d"]]; ds_ = X.d.dt.normalize(); key = pd.DataFrame({"s": X.s, "q": ds_}).drop_duplicates(); mp = {(s, q): at(s, q, P, D) for s, q in zip(key.s, key.q)}; X["cap"] = [mp[a, b] for a, b in zip(X.s, ds_)]; PX = {s: (c, ok) for _, s, c, ok in Q}
    H = X[X.mv >= .04]; H = score(H); LO = score(X[X.mv < .04]); t = cut(H); H.to_pickle(f"{SP}/bb/panic.pkl"); G = once(H[H.점수 >= t]); R = once(H[H.점수 < t]); B, S = G[G.cap >= 1e10], G[G.cap < 1e10]; RB, RS = R[R.cap >= 1e10], R[R.cap < 1e10]
    print(f"하단 밖 봉 {len(H)}개, 점수 경계 {t:.3f}(위 {(H.점수 >= t).sum() / H.점수.notna().sum():.0%})\n(1) 100억↑ {f(B)} 보유 {((B.e - B.d).dt.total_seconds() / 86400).mean():.1f}일 손절 {(B.w == '손절').sum()} | 나머지 {f(RB)}"); a, ra = B.s.isin(half), RB.s.isin(half)
    print("(2)", " | ".join(f"{n} {f(x)} 나머지 {y.r.mean():+.2%}" for n, x, y in (("A", B[a], RB[ra]), ("B", B[~a], RB[~ra]), ("24~25", B[B.d < "2026"], RB[RB.d < "2026"]), ("26", B[B.d >= "2026"], RB[RB.d >= "2026"]), ("100억 미만", S, RS))))
    h = H.dropna(subset=["점수"]); q5 = pd.qcut(h.점수, 5, labels=False); v = [once(h[q5 == k]) for k in range(5)]; v = [x[x.cap >= 1e10] for x in v]; mm = [x.r.mean() for x in v]; print("(3) 다섯 칸(100억↑):", " → ".join(f(x) for x in v), f"순위 상관 {pd.Series(mm).rank().corr(pd.Series(range(5))):.2f}")
    fw = lambda s, ts: (lambda c: [c.iloc[min(k + 15, len(c) - 1)] / c.iloc[k] - 1 if 0 <= k < len(c) - 15 else np.nan for k in ts])(PX[s][0]); by = {s: np.array([PX[s][0].index.get_loc(d) for d in g.d]) for s, g in B.groupby("s")}; grid = {s: len(PX[s][0]) for s in by}; real = np.nanmean(np.concatenate([fw(s, k) for s, k in by.items()])); g = np.random.default_rng(8); ff = {s: np.r_[(PX[s][0].values[15:] / PX[s][0].values[:-15] - 1), np.full(15, np.nan)] for s in by}; elig = {s: PX[s][1] for s in by}; nul = []
    for _ in range(1000):
        o = int(g.integers(60, 2400)); y = []
        for s, k in by.items(): n = grid[s]; kk = (k + o) % n; kk = kk[elig[s][kk]]; y.append(ff[s][kk])
        nul.append(np.nanmean(np.concatenate(y)))
    print(f"(4) 15봉 뒤 수익 {real:+.2%} | 날짜를 민 가짜 중간 {np.median(nul):+.2%} 95% {np.quantile(nul, .95):+.2%} 우연 확률 {(np.array(nul) >= real).mean():.1%}")
    for k in F4: y = score(X[X.mv >= .04], [z for z in F4 if z != k]); tt = cut(y); x, r0 = once(y[(y.점수 >= tt) & (y.cap >= 1e10)]), once(y[(y.점수 < tt) & (y.cap >= 1e10)]); print(f"(5) {k} 빼면 {f(x)} 나머지 {r0.r.mean():+.2%}", end=" | ")
    x, y = once(LO[LO.점수 >= t]), once(LO[LO.점수 < t]); print(f"\n덜 움직이는 종목(2.5~4%, 100억↑) {f(x[x.cap >= 1e10])} 나머지 {f(y[y.cap >= 1e10])}")
    T1, _, X2, C0, O0 = pd.read_pickle(f"{SP}/bb/alt3.pkl"); C, O_ = {"SOXL": C0["SOXL"]}, {}
    for s in B.s.unique(): z, _ = clean(Z[s], D[s]); C[s] = pd.Series(z.c.values, z.index + pd.Timedelta("1h")); O_[s] = z.o
    y = B[B.d >= "2024-12-24"].sort_values(["d", "dv"], ascending=[True, False]).assign(st=2).reset_index(drop=True); w = [altk(T1, y.assign(z=g.random(len(y))), "z", C, O_, 3)[1] for _ in range(25)]; repk("통장 전략 1+2", *altk(T1, y, "dv", C, O_, 3), C); print(f"   무작위 중간 {np.median(w) - 1:+.0%} 하위10% {np.quantile(w, .1) - 1:+.0%} | 신호 2년 {f(y)}")
