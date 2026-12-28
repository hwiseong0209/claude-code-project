"""boll_fill.py로 채운 종목까지 넣은 전체 시험(12/28). 규칙은 그대로. python3 boll_full.py SP"""
from boll_acct import *
def full():
    D = load(); Z = pd.read_pickle(f"{SP}/bb/h1.pkl"); F, D2 = pd.read_pickle(f"{SP}/bb/fill.pkl"); return {**D, **D2}, {**Z, **F}, set(F)
if __name__ == "__main__":
    D, Z, F = full(); g = np.random.default_rng(0)
    with Pool(4) as p:
        X = table(Z, D, p, cap=5); X.drop(columns="path").to_pickle(f"{SP}/bb/C6.pkl"); yy = lambda q: {int(k): f"{v.mean():+.1%}({len(v)})" for k, v in q.groupby(q.d.dt.year).r}; n = X.s.isin(F)
        for t, q in (("새로 채운 종목(안 본 것)", X[n]), ("원래 종목", X[~n]), ("전체", X)): print(f"{t}: {desc(q)}\n     ", yy(q))
        print("새 종목별", X[n].groupby("s").r.agg(["size", "mean"]).sort_values("size", ascending=False).head(14).round(3).T.to_dict()); print("석 달마다", {str(k): f"{v.mean():+.1%}({len(v)})" for k, v in X.groupby(X.d.dt.to_period("Q")).r})
        for t, kw in (("2.25σ", dict(K=2.25)), ("2.75σ", dict(K=2.75)), ("움직임 3.5%", dict(m=.035)), ("움직임 5%", dict(m=.05)), ("손절 -15%", dict(st=.15)), ("손절 없음", dict(st=0)), ("기간 없음", dict(cap=0)), ("다음 봉 시가 매수", dict(late=True))): q = table(Z, D, p, **{"cap": 5, **kw}); print(f"  이웃 {t}: {desc(q)} | 새 종목 {q[q.s.isin(F)].r.mean():+.2%}")
    for k in (1, 2): T, e = acct(X, k); w = [acct(X, k, rng=g)[1][-1] - 1 for _ in range(60)]; print(f"자리 {k}개(거래대금 큰 것부터): {len(T)}번 한 번 {T.r.mean():+.2%} 계좌 {e[-1] - 1:+.0%} 낙폭 {dd(e):.0%} | 무작위 중간 {np.median(w):+.0%} 하위10% {np.quantile(w, .1):+.0%}")
