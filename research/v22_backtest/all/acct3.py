import sys, numpy as np, pandas as pd; SP = sys.argv[1]; A = pd.read_pickle(f"{SP}/all/big3.pkl"); sys.path.insert(0, f"{SP}/pf"); import relax as X; E = X.DEV; s = E["SPY"].c; up = (s > s.rolling(200).mean()); days = s.index[s.index >= "2000"]; pos = {d: i for i, d in enumerate(days)}
def acct(x, slot, extra):
    by = {d: z.sort_values("rk") for d, z in x.groupby("d")}; cur = 1.; op = []; c = []; n = 0; rr = []
    for i, d in enumerate(days):
        for o in [o for o in op if o[0] <= i]: cur += o[1] * o[2]; op.remove(o)
        if d in by and len(op) < slot:
            for q in by[d].head(slot - len(op) ).itertuples(): op.append((i + q.n, cur / slot, q.r + extra)); n += 1; rr.append(q.r + extra)
        c.append(cur)
    c = pd.Series(c, days); f = lambda u: ((u.iloc[-1] / u.iloc[0]) ** (365.25 / (u.index[-1] - u.index[0]).days) - 1) * 100; rr = np.array(rr); return f"1년 {n/27:.0f}번 {(rr>0).mean():.0%} {rr[rr>0].mean()/-rr[rr<=0].mean():.2f}:1 {rr.mean()*100:+.2f}% | 연 {f(c):.1f}%/{(c/c.cummax()-1).min()*100:.0f}% | 00~12 {f(c[:'2012']):.1f} 13~24 {f(c['2013':'2024-12-20']):.1f} 최근2년 {f(c['2024-12-22':]):.1f}"
for nm in ("가 볼린저", "다 RSI2"):
    x = A[(A.k == nm) & (A.ent == "종가") & A.d.isin(set(days))]; w = up.reindex(x.d).values
    for l, q in (("상위300", x), ("상위100", x[x.rk <= 100]), ("상위30", x[x.rk <= 30])):
        for e, en in ((0, "0.2%"), (.0012, "0.08%")): print(nm, l, "비용", en, acct(q, 5, e))
    for l, m in (("시장 200일선 위", w == True), ("시장 200일선 아래", w == False)): q = x[m & (x.rk <= 100).values]; print("   ", nm, "상위100", l, f"{len(q)}번 {(q.r>0).mean():.0%} {q.r[q.r>0].mean()/-q.r[q.r<=0].mean():.2f}:1 {q.r.mean()*100:+.2f}%", "계좌", acct(q, 5, 0))
