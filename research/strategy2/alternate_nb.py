"""alternate.py '나'의 이웃 시험(12/28): 전략 2 숫자를 하나씩 바꿔도 무작위 중간값이 전략 1만보다 나은가.
결과: 2.25~3.0표준편차, 움직임 5%, 손절 -15%, 3일, 기간 없음은 84~100% 나음. 2.0표준편차 8%, 움직임 3% 0%, 손절 -10% 52%, 한 봉 늦게 60%는 안 됨"""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy2"); import alternate as A; from alternate import *
if __name__ == "__main__":
    D, Z, F = full(); T1, _, _, C0, O0 = pd.read_pickle(f"{SP}/bb/alt.pkl"); g = np.random.default_rng(4); A.C = {**{s: (lambda b: pd.Series(b.c.values, b.index + pd.Timedelta(hours=4)))(bars(z)) for s, z in Z.items()}, "SOXL": C0["SOXL"]}; A.O_ = {s: bars(z).o for s, z in Z.items()}; base = A.alt(T1, pd.read_pickle(f"{SP}/bb/alt.pkl")[1], "가", use2=False)[1]
    with Pool(4) as p:
        for t, kw in (("2.0σ", dict(K=2.)), ("2.25σ", dict(K=2.25)), ("2.75σ", dict(K=2.75)), ("3.0σ", dict(K=3.)), ("움직임 3%", dict(m=.03)), ("움직임 5%", dict(m=.05)), ("손절 -15%", dict(st=.15)), ("손절 -10%", dict(st=.1)), ("3일", dict(cap=3)), ("기간 없음", dict(cap=0)), ("한 봉 늦게 삼", dict(late=True))):
            X = table(Z, D, p, **{"cap": 5, **kw}); X = X[X.d >= START].reset_index(drop=True); w = np.array([A.alt(T1, X.assign(z=g.random(len(X))), "나", 1, key="z")[1] for _ in range(25)]); print(f"{t}: 신호 {len(X)} {X.r.mean():+.2%} | 거래대금 순 {A.alt(T1, X, '나', 1)[1] - 1:+.0%} | 무작위 중간 {np.median(w) - 1:+.0%} 전략 1만보다 나음 {(w > base).mean():.0%}", flush=True)
