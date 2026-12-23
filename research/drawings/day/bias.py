import sys, numpy as np, pandas as pd; SP = sys.argv[1]; src = open(f"{SP}/day/more.py").read(); a = src.index('q = y[~y.real & (y["size"] <= 1)]'); exec(src[:a].replace('print(', '(lambda *z: None)('))
y["R"] = y["깊닿"] * 300 + .4; y["rR"] = y["r깊닿"] * 300 + .4
def dd(b):
    K = []
    for r in b.sort_values("d").itertuples():
        w = {"15m": 0, "10m": 1, "5m": 2, "30m": 3, "60mx": 4}[r.iv]; o = next((z for z in K if z[1] == r.sd and abs(z[2] - r.sig) <= pd.Timedelta("40min") and abs(z[3] - r.d) <= pd.Timedelta("60min")), None)
        if o is None: K.append([r.Index, r.sd, r.sig, r.d, w])
        elif w < o[4]: o[0], o[4] = r.Index, w
    return b.loc[[z[0] for z in K]]
def f(b): b = dd(b); return f"{len(b)}번 승 {(b.R>0).sum()} ({(b.R>0).mean():.0%}) 평균 {b.R.mean():+.2f} (아무때 {b.rR.mean():+.2f}) 이길때 {b.R[b.R>0].mean():+.1f} 질때 {b.R[b.R<=0].mean():+.1f} 가장 큰 셋 {b.R.nlargest(3).round(1).tolist()}"
b = y[~y.real & (y["size"] <= 1)]; ok = b.trend & (b.cnt >= 2)
print("조건 맞는 것 전부(빈 봉 없는지는 안 봄)", f(b[ok])); print("  이어진 구간만(full>=.95)", f(b[ok & (b.full >= .95)])); print("  +하루 안", f(b[ok & (b.full >= .95) & b.same])); print("  +하루 넘김", f(b[ok & (b.full >= .95) & ~b.same])); print("  +빈 봉·다듬은 봉 없음(이번 그림+지난 그림)", f(b[ok & b.same & (b.miss == 0) & (b.trim == 0)]))
q = dd(b[ok & (b.full >= .95)]); q["봉"] = q.ex - q.j; print("진입 뒤 1봉 안 손절", f"{((q.why=='손절') & (q['봉']<=1)).sum()}/{len(q)}")
n = t = 0
for r in q[q.why == "손절"].itertuples():
    D = X[r.iv]; w = D.iloc[int(r.ex)+1:int(r.ex)+1+60]; n += 1; t += bool((w.h >= r.tp).any() if r.sd > 0 else (w.l <= r.tp).any())
print("손절 뒤 60봉 안에 원래 익절가 감", t, "/", n)
print(q.assign(s=q.sig.dt.tz_convert("Asia/Seoul").dt.strftime("%y-%m-%d %H:%M"))[["iv", "sd", "s", "cnt", "same", "miss", "trim", "why", "봉", "R"]].round(2).to_string())
