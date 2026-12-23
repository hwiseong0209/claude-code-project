import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/pf"); import noise as X; from multiprocessing import Pool
S = "NVDA AMD AVGO TSM INTC MRVL LRCX AMAT KLAC ARM QCOM ASML".split(); O = "TSLA PLTR AAPL MSFT META AMZN GOOGL NFLX".split()
with Pool(4) as p: Z = p.map(X.run, S + O)
x = pd.concat([z[0].assign(tk=t) for t, z in zip(S + O, Z)]); K = .0008
def g(y):
    r = y.g - K; d = r.groupby(y.d).mean(); return X.f(y, K) + f" 날짜묶음 t{d.mean() / d.std() * len(d) ** .5:+.1f}"
for n, L in (("반도체 12", S), ("그 외 8", O)):
    y = x[x.tk.isin(L)]; a = y.d < "2025-12-22"; print(f"\n{n} (0.08%)"); [print("  ", l, g(y[m])) for l, m in (("롱", y.sd > 0), ("숏", y.sd < 0), ("앞해 롱", a & (y.sd > 0)), ("앞해 숏", a & (y.sd < 0)), ("뒷해 롱", ~a & (y.sd > 0)), ("뒷해 숏", ~a & (y.sd < 0)))]
    q = y.assign(r=(y.g - K) * 100).groupby("tk").r.agg(["size", "mean"]).round(3); print("   종목별 평균", q["mean"].to_dict())
s = pd.read_pickle(f"{SP}/pf/noise.pkl")["SOXX"][0]; r = s.g.values; rng = np.random.default_rng(1); n = np.array([(r * rng.choice([-1, 1], len(r))).mean() for _ in range(20000)]); print("\nSOXX 롱+숏", len(r), f"평균 {r.mean():+.3%} 방향 무작위가 더 좋은 비율 {(n >= r.mean()).mean():.1%} 큰 이익 5번 빼면 {np.sort(r)[:-5].mean():+.3%}", "| 0.067% 빼고 3배(토스)", f"{((r * 3 - .002).mean()):+.2%} 승률 {(r * 3 > .002).mean():.0%}", "하루", round(len(r) / s.d.nunique(), 2), "번, 거래한 날", s.d.nunique()); print("들어간 시각", (s.t.value_counts(normalize=True).head(4) * 100).round(0).to_dict())
