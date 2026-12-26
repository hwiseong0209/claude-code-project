"""비중 기준(1차 = 그때 보유금액의 50%, 2차 = 나머지 50%)으로 복리. 신호 20번·40번 뒤 결과와 멈춤선(시작 대비 -35%, 최고점 대비 -35%)에 걸릴 확률. 뽑는 방법은 next_year.py와 같음."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from early_tp import *; import old, calib_day as CD
rng = np.random.default_rng(3)
def sim(groups, n, B=20000, b=4):
    P_ = [np.asarray(g) for g in groups if len(g) >= b]; w = np.array([len(g) for g in P_], float); w /= w.sum(); k = -(-n // b); out = np.empty((B, k * b)); gi = rng.choice(len(P_), (B, k), p=w); u = rng.random((B, k))
    for a, g in enumerate(P_): m = gi == a; s = (u[m] * (len(g) - b + 1)).astype(int); out.reshape(B, k, b)[m] = g[s[:, None] + np.arange(b)]
    e = np.concatenate([np.ones((B, 1)), (1 + out[:, :n]).cumprod(1)], 1); f = e[:, -1] - 1; pk = (e / np.maximum.accumulate(e, 1)).min(1) - 1; q = lambda x: f"{np.quantile(f, x):+.0%}"; return f"{n}번 뒤 잃고 있음 {(f <= 0).mean():.0%} 중간 {q(.5)} 나쁜 10% {q(.1)} 좋은 10% {q(.9)} | 시작 대비 -35% {(e.min(1) <= .65).mean():.0%} 최고점 대비 -35% {(pk <= -.35).mean():.0%} -30% {(pk <= -.3).mean():.0%} | 낙폭 중간 {np.median(pk):.0%}"
S = CD.day("SOXL"); o = old.go(S); o = o[o.d < "2024"]; g = [g3(p, 40, None, 1, 26) for _, p in L]; T = pd.concat(g[1:])
for nm, G in (("최근 안 본 자료", [x.r.values for x in g[1:]]), ("2010~2023 흉내", [o.r.values])): print(nm); [print("   ", sim(G, n)) for n in (20, 40)]
A = pd.concat(g); q = A[A.why == "손절"]; print("손절 평균: 1차만", f"{q.r[~q['add']].mean():+.1%}", "2차까지", f"{q.r[q['add']].mean():+.1%}", "| 네 상품 최악", f"{A.r.min():+.1%}")
