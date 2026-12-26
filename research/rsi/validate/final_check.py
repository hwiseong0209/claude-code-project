"""12/26 마지막 검사(돈 넣기 전). 결과 보기 전 기준:
C1 여러 방법을 시험하고 고른 것 감안: 시험 횟수 100·1000번 중 최고가 우연히 낼 t값보다 속슬 2년 t가 커야 함. C2 '크게 출렁이면 번다'가 2010~2023(앞 60일 하루 움직임 5%·6%·7% 이상)에서도 플러스이고 아무 때 산 것보다 나아야 함.
C3 2010~2026 전체 흉내가 0보다 크다고 할 수 있어야 함(t>2). C4 안 본 진짜 봉(속슬 2024, KORU, TECL, TQQQ)을 같은 주끼리 묶어도 아무 때 산 것보다 t>2. C5 큰 수익 3번을 빼도 플러스, 두 해 모두 플러스."""
import sys, os, math, numpy as np, pandas as pd; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from early_tp import *; import old, calib_day as CD; from statistics import NormalDist as ND
rng = np.random.default_rng(7); t_ = lambda v: v.mean() / v.std(ddof=1) * len(v) ** .5; f = lambda v: f"{len(v)}번 승 {(v > 0).mean():.0%} 평균 {v.mean():+.2%} t {t_(v):.1f}" if len(v) > 2 else f"{len(v)}번"
def boot(v, w): u = [g.values for _, g in v.groupby(w)]; m = [np.concatenate([u[i] for i in rng.integers(0, len(u), len(u))]).mean() for _ in range(4000)]; return np.quantile(m, [.05, .5, .95]), np.mean(np.array(m) > 0)
R2 = {n: g3(L[0][1], 40, None, mx, ad) for n, mx, ad in (("지금 봇", 1, 26), ("언제든 2차", 999, 30))}
for n, a in R2.items():
    q, pr = boot(a.r, a.d.dt.to_period("W")); s = a.r.sort_values(); y = a.d < "2025-12-24"; print(f"[속슬 2년 {n}]", f(a.r), "| 90% 범위", [f"{x:+.1%}" for x in q], "| 큰 수익 3번 빼면", f"{s[:-3].mean():+.2%}", "| 앞해", f"{a.r[y].mean():+.2%}", "뒷해", f"{a.r[~y].mean():+.2%}")
g_ = .5772; [print(f"C1 시험 {n}번 중 우연 최고 t ≈ {(1 - g_) * ND().inv_cdf(1 - 1 / n) + g_ * ND().inv_cdf(1 - 1 / (n * math.e)):.1f}") for n in (30, 100, 1000)]
S = CD.day("SOXL"); vol = S.c.pct_change().abs().rolling(60).mean().shift(1); w = list(range(60, 2 * len(S) - 40)); B = old.go(S, ent=w); B["v"] = vol.reindex(B.d).values
for n in (6, 7, 9):
    A = old.go(S, n=n); A["v"] = vol.reindex(A.d).values; o, z = A[A.d < "2024"], A[A.d >= "2024"]; bo = B[B.d < "2024"]; print(f"[흉내 RSI{n}] 2010~2023", f(o.r), "| 2024~", f(z.r), "| 전체", f(A.r))
    for lo, hi in ((0, .03), (.03, .04), (.04, .05), (.05, .06), (.06, 9), (.05, 9)): k, m, b = o.r[(o.v >= lo) & (o.v < hi)], z.r[(z.v >= lo) & (z.v < hi)], bo.r[(bo.v >= lo) & (bo.v < hi)]; print(f"   하루 {lo:.0%}~{'' if hi > 1 else f'{hi:.0%}'}: 2010~2023 {f(k)} (아무 때 {b.mean():+.2%}) | 2024~ {f(m)}")
print("앞 60일 하루 움직임: 해마다", {y: f"{v:.1%}" for y, v in vol.groupby(vol.index.year).mean().items()}, "지금", f"{S.c.pct_change().abs().tail(60).mean():.1%}")
A = old.go(S); o = A[(A.d < "2024") & (A.d.map(vol) >= .05)]; print("2010~2023 출렁일 때 산 것(5%↑) 해마다", {int(y): f"{len(v)}번 {v.sum():+.0%}" for y, v in o.r.groupby(o.d.dt.year)})
U = [];
for nm, p in L[1:]:
    a = g3(p, 40, None, 1, 26); k = np.where(p.h)[0]; k = k[(k > 30) & (k < p.n - 5)]; V = go(p, ent=k); e = pd.Series([x[7] for x in V], [p.e[x[0]] for x in V]); U.append(pd.DataFrame({"d": a.d, "x": [r - e[(e.index >= d - pd.Timedelta(days=15)) & (e.index <= d + pd.Timedelta(days=15))].mean() for d, r in zip(a.d, a.r)], "r": a.r}))
U = pd.concat(U); W = U.groupby(U.d.dt.to_period("W"))[["x", "r"]].mean(); M = U.groupby(U.d.dt.to_period("M"))[["x", "r"]].mean(); print("C4 안 본 진짜 봉", f(U.r), "| 같은 시기 아무 때보다", f"{U.x.mean():+.2%}", f"주로 묶은 t {t_(W.x):.1f} ({len(W)}주) 달로 묶은 t {t_(M.x):.1f} ({len(M)}달) | 0보다 큰지: 주 {t_(W.r):.1f} 달 {t_(M.r):.1f}")
