"""앞으로 신호 20번(약 1년)·40번 뒤: 돈을 잃고 있을 확률, 정한 돈의 35%(500만 중 175만)를 잃어 멈출 확률. 거래를 이어진 4번씩 묶어 무작위로 뽑음(연달아 잃는 버릇 반영). 금액은 늘리지 않고 매번 같은 돈."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from early_tp import *; import old, calib_day as CD
rng = np.random.default_rng(3)
def sim(groups, n, B=20000, b=4):
    P_ = [np.asarray(g) for g in groups if len(g) >= b]; w = np.array([len(g) for g in P_], float); w /= w.sum(); k = -(-n // b); out = np.empty((B, k * b)); gi = rng.choice(len(P_), (B, k), p=w); u = rng.random((B, k))
    for a, g in enumerate(P_): m = gi == a; s = (u[m] * (len(g) - b + 1)).astype(int); out.reshape(B, k, b)[m] = g[s[:, None] + np.arange(b)]
    c = out[:, :n].cumsum(1); return f"{n}번 뒤 잃고 있음 {(c[:, -1] <= 0).mean():.0%}, 중간 {np.median(c[:, -1]):+.0%}, 나쁜 10% {np.quantile(c[:, -1], .1):+.0%}, 좋은 10% {np.quantile(c[:, -1], .9):+.0%}, 도중 -35% 멈춤 {(c.min(1) <= -.35).mean():.0%}"
S = CD.day("SOXL"); o = old.go(S); o = o[o.d < "2024"]; g = [g3(p, 40, None, 1, 26).r.values for _, p in L]
for nm, G in (("속슬 최근 2년(본 자료)", g[:1]), ("최근 안 본 자료: 속슬 2024·KORU·TECL·TQQQ", g[1:]), ("속슬 2010~2023 흉내", [o.r.values])): print(nm, sum(map(len, G)), "번 평균", f"{np.concatenate(G).mean():+.2%}"); [print("   ", sim(G, n)) for n in (20, 40)]
y = o.r.groupby(o.d.dt.year).sum(); print("2010~2023 해마다 합", {int(k): f"{v:+.0%}" for k, v in y.items()}, "플러스 해", int((y > 0).sum()), "/", len(y))
