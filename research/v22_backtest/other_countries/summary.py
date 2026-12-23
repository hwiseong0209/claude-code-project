import sys, numpy as np, pandas as pd; SP = sys.argv[1]
def st(s): y = (s.index[-1] - s.index[0]).days / 365.25; return f"연 {((s.iloc[-1] / s.iloc[0]) ** (1 / y) - 1) * 100:+.1f}% 낙폭 {(s / s.cummax() - 1).min() * 100:.0f}% 1000만→{1000 * s.iloc[-1] / s.iloc[0]:,.0f}만"
a = pd.read_pickle(f"{SP}/cn/상해종합.pkl"); b = pd.read_pickle(f"{SP}/cn/나스닥종합.pkl"); b = b[b.index >= a.index[0]]
for n, x in (("상해", a), ("나스닥종합 같은 기간", b)):
    for c in ("v22", "단순", "보유"): print(n, c, st(x[c]))
    s = x.v22; d = s / s.cummax() - 1; print("   최고점 다시 못 넘은 가장 긴 기간(년)", round(max((g.index[-1] - g.index[0]).days for _, g in s.groupby((d == 0).cumsum())) / 365.25, 1), "낙폭 바닥", d.idxmin().date(), "고점", s[:d.idxmin()].idxmax().date()); y = s.resample("YE").last().pct_change().dropna(); print("   마이너스 해", (y < 0).sum(), "/", len(y))
r = a.v22.pct_change().fillna(0); print("제일 좋은 해 2006 빼면", f"{np.prod(1 + r[r.index.year != 2006]) - 1:+.0%}")
