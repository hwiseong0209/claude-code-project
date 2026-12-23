"""SQ1 부품 점검 + 디플레이티드 샤프(여러 번 시험한 영향 보정)"""
import math, numpy as np, pandas as pd, pickle
from sq1 import load, build, backtest, line, stats, SP
m, e21 = load(); idx = m["idx"]
for nm, kw, bt in (("SQ1 기본", {}, {}), ("GARCH 대신 20일 변동성", dict(use=("hmm", "trend", "rev")), {}),
                   ("HMM 빼기", dict(use=("garch", "trend", "rev")), {}), ("추세(모멘텀·칼만) 빼기", dict(use=("garch", "hmm", "rev")), {}),
                   ("역추세 빼기", dict(use=("garch", "hmm", "trend")), {}), ("신호 없이 변동성만(μ 고정)", dict(use=("garch",)), {}),
                   ("숏 허용(−1배까지)", dict(lo=-1.0), {}), ("하루 늦게 매매", {}, dict(lag=2))):
    if kw.get("use") == ("garch",):     # 신호 없음: μ̂ = 과거 평균(릿지 계수 0) → 순수 변동성 관리
        import sq1; old = sq1.RIDGE; sq1.RIDGE = 1e9; L, _ = build(m, use=("garch", "hmm")); sq1.RIDGE = old
    else:
        L, _ = build(m, **kw)
    eq, lev = backtest(m, L, **bt); print(line(nm, eq), flush=True)
# 디플레이티드 샤프 (Bailey & López de Prado 2014)
Phi = lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2)))
def Pinv(p):
    lo, hi = -10.0, 10.0
    for _ in range(100):
        mid = (lo + hi) / 2; lo, hi = (mid, hi) if Phi(mid) < p else (lo, mid)
    return (lo + hi) / 2
def dsr(e, a, N):
    r = e[e.index >= a].pct_change().dropna().to_numpy(); T = len(r)
    sr = r.mean() / r.std(); sk = ((r - r.mean()) ** 3).mean() / r.std() ** 3; ku = ((r - r.mean()) ** 4).mean() / r.std() ** 4
    g = 0.5772156649
    sr0 = 0.0 if N <= 1 else math.sqrt(1 / T) * ((1 - g) * Pinv(1 - 1 / N) + g * Pinv(1 - 1 / (N * math.e)))
    z = (sr - sr0) * math.sqrt(T - 1) / math.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2)
    return sr * math.sqrt(252), sr0 * math.sqrt(252), Phi(z)
sq = pickle.load(open(f"{SP}/sq1_main.pkl", "rb"))["eq"]
qqq = (1 + m["r1"]).cumprod()
for nm, e in (("v21", e21), ("SQ1", sq)):
    for N in (1, 100, 1000, 5000):
        s, s0, p = dsr(e, "2002-01-02", N)
        print(f"{nm} 2002~ 샤프 {s:.2f} | 시험 {N}번이면 운으로 나올 최고 샤프 {s0:.2f} | 진짜 실력(샤프>그 값)일 확률 {p*100:.1f}%")
# v21이 나스닥100 보유보다 샤프가 높을 확률 (차이 수익률의 PSR)
d = (e21.pct_change() - qqq.pct_change()).dropna(); d = d[d.index >= "2002-01-02"]
print(f"v21 − 나스닥100 일수익 차이: 연 {d.mean()*252*100:.1f}%p, t값 {d.mean()/d.std()*math.sqrt(len(d)):.2f}")
