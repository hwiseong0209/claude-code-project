"""majors.py에서 아깝게 떨어진 '메이저 5일 -12%'를 다시 봄(12/28, 한 번 떨어진 뒤의 두 번째 확인임을 적어 둠). 시총 500억 달러 이상.
결과 보기 전에 정함: (1) 이웃 9칸(3·5·7일 x -10·-12·-15%) 중 7칸 이상이 +1% 이상 (2) 4거래일 보유(사용자: 5일 안 넘게)로 속슬과 번갈아 3종목: 무작위 중간값이 전략 1만(+618%)보다 낫고 3분의 2 이상 나으며 낙폭 -40%보다 얕음 (3) 통장에서 한 번 평균 +1% 이상. 겹치면 많이 빠진 것부터가 아니라 시총 큰 것부터(메이저 우선).
결과: 불합격. 이웃은 7/9 통과했으나 통장에서 한 번 평균 +0.30%, +639%/-44%(4거래일), 3일 +430%, 5일 +390%. 48종목은 시간봉이 없어 속슬로 갈아탈 때 정규장 시가까지 기다리게 돼 조금 불리한 계산임(속슬 43번 중 40번)."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from majors import *; from alt3 import mtm, START, T930, T16; from alt3k import altk, repk
def cell(a):
    s, d, cs = a; ok = elig(d, cs); R = []
    if not ok.any(): return R
    cp = (shares(*cs).reindex(d.index.union(shares(*cs).index)).ffill().bfill().reindex(d.index) * d.c); o = d.o
    for n in (3, 5, 7):
        g = (d.c / d.c.shift(n) - 1).values
        for k in (10, 12, 15):
            for h in ((3, 4, 5) if (n, k) == (5, 12) else (4,)): R += [(s, (n, k, h), *t[:5], cp[t[0]], o[t[1]]) for t in run(d, np.flatnonzero(ok & (g <= -k / 100)), h, .15)]
    return R
if __name__ == "__main__":
    D = data(); P = pd.read_pickle(f"{SP}/bb/capall.pkl"); G = [s for s in D if len(D[s]) > 260 and P.get(s) is not None and len(P[s][0])]; from boll_4h import bars; Z = pd.read_pickle(f"{SP}/bb/h1.pkl"); Z.update(pd.read_pickle(f"{SP}/bb/fill.pkl")[0]); miss = set(); T1, V, X2, C, O_ = pd.read_pickle(f"{SP}/bb/alt3.pkl")
    with Pool(4) as p: X = pd.DataFrame([r for q in p.map(cell, [(s, D[s], P[s]) for s in G], chunksize=10) for r in q], columns="s k d0 d e r why dv p".split())
    X["d"], X["e"] = pd.to_datetime(X.d) + T930, pd.to_datetime(X.e) + T16; N = X[X.d >= CUT]; good = 0
    for n in (3, 5, 7):
        for k in (10, 12, 15): x = N[N.k == (n, k, 4)]; good += x.r.mean() >= .01; print(f"{n}일 -{k}%: {len(x)}번 승 {(x.r > 0).mean():.0%} {x.r.mean():+.2%} 해마다", {int(a): f"{b.mean():+.1%}" for a, b in x.groupby(x.d.dt.year).r if a > 2023}, "22~23", f"{X[(X.k == (n, k, 4)) & (X.d < CUT)].r.mean():+.2%}")
    print("이웃 +1% 이상", good, "/9"); g = np.random.default_rng(4); base = altk(T1, X2.iloc[:0], "dv", C, O_, 3)[1]
    for h in (3, 4, 5):
        x = N[(N.k == (5, 12, h)) & (N.d >= START)].assign(st=3).sort_values(["d", "dv"], ascending=[True, False]).reset_index(drop=True)
        for s in set(x.s):
            if s in Z: b4 = bars(Z[s]); C[s] = pd.Series(b4.c.values, b4.index + pd.Timedelta("4h")); O_[s] = b4.o; continue
            if s not in C: miss.add(s); d = D[s]["2024-12-01":]; C[s] = pd.Series(np.c_[d.o.values, d.c.values].ravel(), np.c_[(d.index + T930).values, (d.index + T16).values].ravel()); O_[s] = pd.Series(d.o.values, d.index + T930)
        TT, e = altk(T1, x, "dv", C, O_, 3); print("시간봉 없어 정규장 시가로만 파는 종목", len(miss), "/", x.s.nunique()); repk(f"## {h}거래일 보유, 신호 {len(x)}번 {x.r.mean():+.2%}", TT, e, C); w = np.array([altk(T1, x.assign(z=g.random(len(x))), "z", C, O_, 3)[1] for _ in range(20)]); b = np.sort(TT[TT.st == 3].r.values / 3); print(f"     무작위 중간 {np.median(w) - 1:+.0%} 하위10% {np.quantile(w, .1) - 1:+.0%} 나음 {(w > base).mean():.0%} | 이 전략 몫 {np.prod(1 + b):.2f}배, 제일 좋은 3번 빼면 {np.prod(1 + b[:-3]):.2f}배")
        if h == 4: print("     많이 산 종목", TT[TT.st == 3].s.value_counts().head(25).to_dict())
