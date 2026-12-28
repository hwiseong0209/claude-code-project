"""전략 2 후보(12/28 사용자, GDXU 토스 120분봉 사진 11/9~12월): "5평선 10평선이 계속 이정도 비율로 떨어지다가 거대 양봉이 60평선을 넘으면서 골드크로스가 나오면 매수".
사진: 105.22(11/10) -> 37.81(11/26) -64% 하락 뒤, 큰 양봉이 60이평을 뚫고 5·10이평이 꺾여 올라감.
규칙(120분봉, 한국 시간 2시간 묶음, big_red.py의 b2, 이평은 그 봉 포함): (가) 앞 60봉 최고 종가가 앞 30봉 최저 종가보다 30% 이상 높음(크게 빠졌음) (나) 그 봉이 양봉, 몸통 +4.5% 이상, 시가 < 60이평 <= 종가 (다) 최근 5봉 안(그 봉 포함)에 5이평이 10이평을 위로 뚫음. 그 봉 종가에 삼.
팔기(사용자가 안 정해서 미리 정함): 5이평이 10이평 아래로 내려온 봉 종가, 또는 산 지 5일 지난 첫 봉 종가, 손절 -20%(닿으면 그 값, 시가가 아래면 시가). 비용 0.2%. 한 상품 한 번에 하나.
합격(결과 보기 전, 모두): (1) GDXU+안 본 3배 21개 합쳐 30번 이상, 평균 플러스 t 2 이상, 보유 하루당 +1% 이상 (2) 안 본 21개만 합쳐도 평균 플러스, 신호 있는 상품의 60% 이상 플러스 (3) 이웃 6개(하락 20%·40%, 몸통 3%·6%, 골드크로스 조건 없음, 5일 보유만) 중 4개 이상 플러스 (4) 2025·2026 모두 플러스(합친 것) (5) 같은 상품 아무 봉에서 같은 팔기 규칙 300번보다 평균이 97.5% 위.
결과: 크게 불합격. 합친 22번 승 23% 평균 -6.99% t -3.9(GDXU 2번 -3.8%·-1.5%), 안 본 12개 중 11개 마이너스, 이웃 6개 모두 마이너스(-2.6~-8.4%), 아무 봉에서 산 것(-0.41%)보다도 나쁨. 폭락 뒤 큰 양봉의 60이평 돌파는 대개 함정이었고 1.5일 안에 데드크로스로 다시 꺾임."""
import sys, os, numpy as np, pandas as pd; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from big_red import b2, U21, FEE; SP = sys.argv[1]
def prep(b):
    c = b.c; return dict(o=b.o.values, h=b.h.values, l=b.l.values, c=c.values, t=b.index.tz_localize(None), m5=c.rolling(5).mean().values, m10=c.rolling(10).mean().values, m60=c.rolling(60).mean().values, hi=c.rolling(60).max().shift(1).values, lo=c.rolling(30).min().shift(1).values)
def ex(q, i, dead=True):
    E = q["c"][i]; S = E * .8
    for j in range(i + 1, len(q["c"])):
        if q["l"][j] <= S: return j, min(q["o"][j], S) / E - 1 - FEE, "손절"
        if dead and q["m5"][j] < q["m10"][j]: return j, q["c"][j] / E - 1 - FEE, "데드"
        if q["t"][j] - q["t"][i] >= pd.Timedelta("5D"): return j, q["c"][j] / E - 1 - FEE, "5일"
    return None
def sig(q, s, fall=.3, body=.045, gc=True, dead=True, start="2024-02-01"):
    o, c, m5, m10, m60 = q["o"], q["c"], q["m5"], q["m10"], q["m60"]; up = (m5 > m10) & (np.r_[True, m5[:-1] <= m10[:-1]]); R = []; nx = 0
    for i in np.flatnonzero((q["hi"] / q["lo"] - 1 >= fall) & (c / o - 1 >= body) & (o < m60) & (c >= m60) & (q["t"] >= start)):
        if i < nx or (gc and not up[max(0, i - 4):i + 1].any()): continue
        x = ex(q, i, dead)
        if x: R.append((s, q["t"][i], q["t"][x[0]], x[1], x[2])); nx = x[0] + 1
    return pd.DataFrame(R, columns="s d e r w".split())
def st(X):
    if len(X) < 2: return f"{len(X)}번"
    hd = (X.e - X.d).dt.total_seconds().mean() / 86400; y = X.groupby(X.d.dt.year).r.agg(["mean", "size"])
    return f"{len(X)}번 승 {(X.r > 0).mean():.0%} 평균 {X.r.mean():+.2%} t {X.r.mean() / X.r.std() * np.sqrt(len(X)):.1f} 보유 {hd:.1f}일 하루당 {X.r.mean() / hd:+.2%} | " + " ".join(f"{k} {v['mean']:+.1%}({int(v['size'])})" for k, v in y.iterrows()) + f" | {X.w.value_counts().to_dict()}"
if __name__ == "__main__":
    O = {}
    for fl in ("pairs", "pairs2", "pairs3"): O.update(pd.read_pickle(f"{SP}/bb/{fl}.pkl")[1])
    Q = {k: prep(b2(O[(k, "h")])) for k in ["GDXU"] + U21}; run = lambda **kw: (lambda X: X.assign(d=pd.to_datetime(X.d), e=pd.to_datetime(X.e), r=X.r.astype(float)))(pd.concat([x for x in (sig(Q[k], k, **kw) for k in Q) if len(x)], ignore_index=True))
    X = run(); u = X[X.s != "GDXU"]; print("## 합친 것:", st(X)); print("   GDXU만:", st(X[X.s == "GDXU"]), [(f"{d:%y-%m-%d %H시}", f"{r:+.1%}", w) for d, r, w in zip(X[X.s == "GDXU"].d, X[X.s == "GDXU"].r, X[X.s == "GDXU"].w)])
    g = u.groupby("s").r.mean(); print(f"   안 본 21개: {st(u)} | 신호 있는 상품 {len(g)}개 중 플러스 {(g > 0).sum()}개 {g.round(3).to_dict()}")
    for lab, kw in (("하락 20%", dict(fall=.2)), ("하락 40%", dict(fall=.4)), ("몸통 3%", dict(body=.03)), ("몸통 6%", dict(body=.06)), ("골드크로스 조건 없음", dict(gc=False)), ("5일 보유만", dict(dead=False))): print(f"   이웃 {lab}: {st(run(**kw))}")
    rng = np.random.default_rng(9); idx = {k: np.flatnonzero(Q[k]["t"] >= "2024-02-01")[:-40] for k in Q}; M = []
    for _ in range(300): M.append(np.mean([ex(Q[s], rng.choice(idx[s]))[1] for s in X.s]))
    M = np.array(M); print(f"   아무 봉 같은 팔기 규칙: 중간 {np.median(M):+.2%} 97.5% {np.quantile(M, .975):+.2%} 신호보다 좋은 비율 {(M >= X.r.mean()).mean():.1%}")
