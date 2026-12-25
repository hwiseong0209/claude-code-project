"""12/25 사용자 생각: 2,000만원을 다 넣고 -200만원(전체의 -10%)에 닿으면 손절, 반등하면 크게 먹기. F10 = 1차에 전액, -10% 손절. F20 = 1차에 전액, -20% 손절. A = 지금. 바꿀 기준은 rescue.py와 같음."""
import sys, os, numpy as np, pandas as pd; from multiprocessing import Pool; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from both import sim, s
def F(z, st): t = sim(z, "A", stop=st, add=0); t["r"] = t.r * 2; return t
def job(x): z = x[1]; k = max(.1, z.c.resample("1D").last().dropna().pct_change().abs().median() / .04); return [t.assign(k=k) for t in (sim(z, "A", stop=.2 * k), F(z, .1 * k), F(z, .2 * k))]
if __name__ == "__main__":
    J = pd.read_pickle(f"{SP}/x/J.pkl"); D = pd.read_pickle(f"{SP}/x/yh60.pkl"); Y = D[0][1]
    with Pool(4) as q: O = q.map(job, D[1:], chunksize=1)
    for i, (n, f) in enumerate((("A 지금", lambda z: sim(z, "A")), ("F10 1차 전액 -10%", lambda z: F(z, .1)), ("F20 1차 전액 -20%", lambda z: F(z, .2)))):
        a, u = f(J), f(Y); v = pd.concat([x[i] for x in O]); w = u[u.d < "2024-12-20"]; m = a.d < "2025-12-24"; L = (a.r <= 0).astype(int); print("##", n); print("  2년 ", s(a), f"앞 {a.r[m].mean():+.2%} 뒤 {a.r[~m].mean():+.2%} 진 돈 합 {2000 * a.r[a.r <= 0].sum():+,.0f}만 번 돈 합 {2000 * a.r[a.r > 0].sum():+,.0f}만 매번 2000만 고정 합 {2000 * a.r.sum():+,.0f}만 연속 짐 {int(L.groupby((L == 0).cumsum()).sum().max())}"); print("  2024", s(w), f"고정 합 {2000 * w.r.sum():+,.0f}만"); print("  39종목", f"{len(v)}번 승 {(v.r > 0).mean():.0%} 평균 환산 {(v.r / v.k).mean():+.2%}")
