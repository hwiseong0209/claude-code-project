"""12/25 사용자 규칙: 2차를 일찍(-X%) 사고, 손실이 1차 금액의 20%(=정한 돈 전체의 10%)가 되면 무조건 손절. 매도 그대로. 비교: 손절 = 1차 '가격' -20% 고정."""
import sys, os, numpy as np, pandas as pd; from multiprocessing import Pool; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from acct_stop import sim5, prep, s
V = [("지금", {}), ("-5% 2차, 1차가 -20% 손절", dict(lv=.05))] + [(f"-{x:.0%} 2차, 손실 200만 손절", dict(lv=x, acct=.1)) for x in (.03, .05, .07, .10)]
def job(x): z = x[1]; k = max(.1, z.c.resample("1D").last().dropna().pct_change().abs().median() / .04); p = prep(z); return [sim5(z, p, .2 * k, **{a: v * k for a, v in kw.items()}).assign(k=k) for _, kw in V]
if __name__ == "__main__":
    J = pd.read_pickle(f"{SP}/x/J.pkl"); D = pd.read_pickle(f"{SP}/x/yh60.pkl"); Y = D[0][1]; pj, py = prep(J), prep(Y)
    with Pool(4) as q: O = q.map(job, D[1:], chunksize=1)
    for i, (n, kw) in enumerate(V):
        a, u = sim5(J, pj, **kw), sim5(Y, py, **kw); w = u[u.d < "2024-12-20"]; v = pd.concat([x[i] for x in O]); m = a.d < "2025-12-24"; lim = 1 - .9 / (.5 + .5 / (1 - kw["lv"])) if "acct" in kw else .2
        print("##", n, f"손절 자리 1차가 -{lim:.1%}"); print("  2년 ", s(a), f"앞 {a.r[m].mean():+.2%} 뒤 {a.r[~m].mean():+.2%} | 2000만 고정: 한 번 {2000 * a.r.mean():+.0f}만 합 {2000 * a.r.sum():+,.0f}만 질 때 {2000 * a.r[a.r <= 0].mean():+.0f}만"); print("  2024", s(w), f"합 {2000 * w.r.sum():+,.0f}만"); print("  39종목", f"{len(v)}번 승 {(v.r > 0).mean():.0%} 평균 환산 {(v.r / v.k).mean():+.2%}")
    B, C = sim5(J, pj, lv=.05).set_index("d"), sim5(J, pj, lv=.05, acct=.1); x = C[C.why == "손절"]; print("200만 손절된 거래", [(f"{d:%y-%m-%d}", f"{r:+.1%}", "가격 -20%였다면", f"{B.r[d]:+.1%}" if d in B.index else "없음") for d, r in zip(x.d, x.r)]); h = sim5(J, pj, lv=.05); hy = sim5(Y, py, lv=.05); print("500+500, 가격 -20%", f"2년 합 {1000 * h.r.sum():+,.0f}만 질 때 {1000 * h.r[h.r <= 0].mean():+.0f}만 최악 {1000 * h.r.min():+.0f}만 | 2024 합 {1000 * hy.r[hy.d < '2024-12-20'].sum():+,.0f}만")
