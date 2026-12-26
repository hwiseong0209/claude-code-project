"""비트마인 ㉯(1일 값차이) 확인(12/26). 결과 보기 전 기준: (1) 6개 짝을 합친 거래가 아무 때나 산 것보다 낫고, 같은 주 거래를 하나로 묶은 t가 2 이상 (2) 이웃 값(1.5σ, 2.5σ / 기간 0.5일, 2일)에서도 비트마인과 합계가 모두 플러스 (3) 비트마인이 한 달 1번 이상."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy2"); import bmnr_eth as M; from bmnr_eth import *
C = {k: pd.read_pickle(f"{SP}/coin/{k}USDT.pkl") for k in ("ETH", "BTC")}; PR = (("BMNR", "ETH", "2025-06-10"), ("SBET", "ETH", "2025-06-10"), ("MSTR", "BTC", "2025-01-02"), ("COIN", "BTC", "2025-01-02"), ("MARA", "BTC", "2025-01-02"), ("RIOT", "BTC", "2025-01-02"))
with X(6) as p: H = dict(p.map(h1, [s for s, _, _ in PR]))
D = {s: prep(H[s], C[k], a) for s, k, a in PR}; rng = np.random.default_rng(0)
def go(d, W, th): q = d.copy(); g = q.beta * (q.Le - q.Le.shift(W)) - (q.Lb - q.Lb.shift(W)); q["z1"] = g / g.rolling(140).std().shift(1) * 2 / th; return run(q, "나")
def rnd(d, t): o = d.o.values; return np.concatenate([[o[min(k + h, len(o) - 1)] / o[k] - 1 - FEE for k, h in zip(rng.integers(150, len(o) - 2, len(t)), np.maximum(t.n.values, 1))] for _ in range(200)]) if len(t) else np.array([])
for W, th in ((7, 2.), (7, 1.5), (7, 2.5), (4, 2.), (14, 2.)):
    T = {s: go(d, W, th) for s, d in D.items()}; A = pd.concat([t.assign(s=s) for s, t in T.items()]); b = T["BMNR"]; R0 = np.mean([rnd(D[s], t).mean() * len(t) for s, t in T.items() if len(t)]) * len(T) / len(A); w = (A.r - R0).groupby(A.d.dt.strftime("%G-%V")).mean(); w0 = A.r.groupby(A.d.dt.strftime("%G-%V")).mean(); t_ = lambda v: v.mean() / v.std() * len(v) ** .5
    print(f"기간 {W / 7:.1f}일 {th}σ | 비트마인 {len(b)}번(한 달 {len(b) / 18.5:.1f}) 승 {(b.r > 0).mean():.0%} 평균 {b.r.mean():+.2%} 최악 {b.r.min():+.0%} | 6개 합 {len(A)}번 승 {(A.r > 0).mean():.0%} 평균 {A.r.mean():+.2%} 아무 때나 {R0:+.2%} | 주로 묶은 t: 0보다 {t_(w0):.1f} 아무 때보다 {t_(w):.1f} | 앞 {A.r[A.d < CUT].mean():+.2%} 뒤 {A.r[A.d >= CUT].mean():+.2%}")
