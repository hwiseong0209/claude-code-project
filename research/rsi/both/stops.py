"""손절 -20%가 끼워맞춘 숫자인가: 손절만 바꿔 봄(속슬 2년, 안 쓴 39종목은 같은 비율로)."""
import sys, os, numpy as np, pandas as pd; from multiprocessing import Pool; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from both import sim
S = (.05, .08, .10, .12, .15, .18, .20, .22, .25, .30, .40, .99)
def a(s): t = sim(pd.read_pickle(f"{SP}/x/J.pkl"), "A", stop=s); return s, t
def o(x):
    t, z = x; dy = z.c.resample("1D").last().dropna().pct_change().abs().median(); return [sim(z, "A", stop=min(.99, max(.005, s * dy / .04))).r.values for s in S]
if __name__ == "__main__":
    D = pd.read_pickle(f"{SP}/x/yh60.pkl")[1:]
    with Pool(4) as p: Q = p.map_async(o, D, chunksize=1); T = p.map(a, S, chunksize=1); Q = Q.get()
    for i, (s, t) in enumerate(T):
        r = t.r.values; m = t.d < "2025-12-24"; v = np.concatenate([q[i] for q in Q]); g = -r[r <= 0].mean() if (r <= 0).any() else np.nan; print(f"-{s:.0%}" if s < .9 else "없음", f"{len(r)}번 승 {(r > 0).mean():.0%} 손절 {(t.why == '손절').sum()} 평균 {r.mean():+.2%} (앞 {r[m].mean():+.2%} 뒤 {r[~m].mean():+.2%}) 최악 {r.min():+.1%} 전액 {np.prod(1 + r) - 1:+.0%} 최장보유 {(t.e - t.d).dt.total_seconds().max() / 86400:.0f}일 마지막 {t.why.iloc[-1]} | 39종목 승 {(v > 0).mean():.0%} 평균 {v.mean():+.2%} 최악 {v.min():+.0%}")
