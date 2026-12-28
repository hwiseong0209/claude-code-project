"""전략 2 후보: 실적 발표(또는 그만한 회사 소식) 갭(12/28 사용자: "ㄱㄱ"). 실적 날짜 자료가 없어 갭+거래량으로 찾음.
종목: fib_dl.py 자료(지금 시가총액 300억 달러 이상 437개, 2023~), 그때 시가총액(지금 x 그때 종가/지금 종가) 100억 달러 이상, 5달러 이상.
A 급락 반등: 시가가 전날 종가보다 7% 넘게 아래 + 그날 거래량이 전날까지 20일 평균의 3배 이상 + QQQ 시가가 전날 종가보다 -1% 위(시장은 멀쩡). 그날 종가에 삼. 목표 = 산 값과 갭 전 종가의 가운데(닿으면 그 값, 시가가 위면 시가), 손절 -10%(본주, 2배 상품이면 -20%), 같은 날 둘 다면 손절, 5번째 거래일 종가에 정리.
B 급등 따라가기: 시가가 7% 넘게 위 + 거래량 3배 + QQQ 시가 +1% 아래. 그날 종가에 사고 5번째 거래일 종가에 정리, 손절 -10%.
수익은 2배 상품으로 샀다고 보고 본주 수익 x2 - 0.2%(수수료). 기간 2024-01~2026-12.
합격(결과 보기 전, 모두): (1) 50번 이상, 한 번 평균 t 2.5 이상 (2) 보유 하루당 +1% 이상(2배 기준) (3) 2024·2025·2026 모두 플러스 (4) 같은 종목 아무 날 같은 매도 규칙 300번보다 평균이 97.5% 위 (5) 이웃 5개(갭 5%·10%, 거래량 2배·4배, 다음 날 시가에 삼) 중 4개 이상 하루당 플러스 (6) 속슬 전략 1과 보유가 겹친 비율 50% 이하(2024-12-24 뒤).
결과: 둘 다 불합격(1·2·3·5번 탈락, 가짜 시험까지 갈 것도 없음). A 급락 반등 317번 승 52% 평균 -0.02% t 0.0 하루당 0%, 이웃 -0.81~+0.09%. B 급등 따라가기 305번 +0.97% t 1.2 하루당 +0.14%, 2025 -0.8%. 5일 보유면 속슬과 겹침이 저절로 45% 안팎."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]
def sig(D, cap, Q, kind, g=.07, k=3, nxt=False):
    R = []
    for s, d in D.items():
        o, h, l, c, v = (d[x].values for x in "ohlcv"); n = len(c); ix = d.index; pc = np.r_[np.nan, c[:-1]]; va = pd.Series(v).rolling(20).mean().shift(1).values; qg = Q.reindex(ix).values
        gap = o / pc - 1; ct = cap[s] * c / c[-1]; m = (ix >= "2024-01-01") & (ct >= 1e10) & (c >= 5) & (v >= k * va) & (gap <= -g if kind == "A" else gap >= g) & (qg > -.01 if kind == "A" else qg < .01)
        for t in np.flatnonzero(m):
            e0 = t + 1 if nxt else t
            if e0 + 1 >= n: continue
            E = o[e0] if nxt else c[t]; T = (E + pc[t]) / 2 if kind == "A" else np.inf
            if T <= E: continue
            R.append((s, ix[t], *ex(o, h, l, c, ix, e0, E, T)))
    return pd.DataFrame(R, columns="s d e r why".split())
def ex(o, h, l, c, ix, e0, E, T, sl=.1, N=5):
    S = E * (1 - sl)
    for j in range(e0 + 1, min(e0 + N, len(c) - 1) + 1):
        if l[j] <= S: x, w = min(o[j], S), "손절"
        elif h[j] >= T: x, w = max(o[j], T), "목표"
        elif j == min(e0 + N, len(c) - 1): x, w = c[j], "5일"
        else: continue
        return ix[j], 2 * (x / E - 1) - .002, w
def fake(D, X, kind, n=300, seed=7):
    g = np.random.default_rng(seed); M = []; P = {s: (d.o.values, d.h.values, d.l.values, d.c.values, d.index, np.flatnonzero((d.index >= "2024-01-01") & (np.arange(len(d)) < len(d) - 6))) for s, d in D.items()}
    for _ in range(n):
        r = []
        for x in X.itertuples():
            o, h, l, c, ix, ok = P[x.s]; t = g.choice(ok); E = c[t]; T = E * (1 + x.tp) if kind == "A" else np.inf; r.append(ex(o, h, l, c, ix, t, E, T)[1])
        M.append(np.mean(r))
    return np.array(M)
def hold(X): return ((X.e - X.d).dt.days).mean()
def stat(X, W):
    if not len(X): return "0번"
    t = X.r.mean() / X.r.std() * np.sqrt(len(X)); y = X.groupby(X.d.dt.year).r.agg(["mean", "size"]); x2 = X[X.d >= "2024-12-24"]; ov = np.mean([any(a <= e and b >= d for a, b in W) for d, e in zip(x2.d + pd.Timedelta("16h"), x2.e + pd.Timedelta("16h"))]) if len(x2) else np.nan
    return f"{len(X)}번 승 {(X.r > 0).mean():.0%} 평균 {X.r.mean():+.2%} t {t:.1f} 보유 {hold(X):.1f}일 하루당 {X.r.mean() / hold(X):+.2%} | " + " ".join(f"{k} {v['mean']:+.1%}({int(v['size'])})" for k, v in y.iterrows()) + f" | {X.why.value_counts(normalize=True).round(2).to_dict()} | 속슬과 겹침 {ov:.0%}"
if __name__ == "__main__":
    SC, D = pd.read_pickle(f"{SP}/fib/d.pkl"); cap = dict(zip(SC.s, SC.cap)); D = {s: d for s, d in D.items() if s in cap and len(d) > 30}; O = {}
    for fl in ("pairs", "pairs2"): O.update(pd.read_pickle(f"{SP}/bb/{fl}.pkl")[1])
    q = O[("QQQ", "d")]; Q = q.o / q.c.shift(1) - 1; T1 = pd.read_pickle(f"{SP}/bb/alt3.pkl")[0]; W = [(min(u[3] for u in v), max(u[4] for u in v)) for v in T1.values()]; print("종목", len(D))
    for kind, nm in (("A", "급락 반등"), ("B", "급등 따라가기")):
        X = sig(D, cap, Q, kind); print(f"## {nm}: {stat(X, W)}")
        if kind == "A": X["tp"] = [((E := 1) and 0) for _ in range(len(X))]
        for lab, kw in (("갭 5%", dict(g=.05)), ("갭 10%", dict(g=.10)), ("거래량 2배", dict(k=2)), ("거래량 4배", dict(k=4)), ("다음 날 시가", dict(nxt=True))): print(f"   이웃 {lab}: {stat(sig(D, cap, Q, kind, **kw), W)}")
        print("   달마다 신호", X.groupby(X.d.dt.strftime("%y-%m")).size().describe()[["mean", "50%", "max"]].round(1).to_dict(), "| 종목 많은 순", X.s.value_counts().head(8).to_dict())
        pd.to_pickle(X, f"{SP}/earn_{kind}.pkl")
