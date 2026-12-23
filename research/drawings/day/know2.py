import sys, io, contextlib, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore"); SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day")
with contextlib.redirect_stdout(io.StringIO()): import know as K
W = K.W; f = W.f
def sig(D, th=5): c = D.c; r = K.rsi2(c); return (r < th) & (c > c.rolling(200).mean()), c > c.rolling(5).mean()
def line(n, D, t): b = W.rnd(D, t); P = [t[t.d < "2013"], t[(t.d >= "2013") & (t.d < "2024-12-22")], t[t.d >= "2024-12-22"]]; print(n, f(t), f"최악 {t.r.min()*100:.0f}% 이길때 {t.r[t.r>0].mean()*100:+.1f} 질때 {t.r[t.r<=0].mean()*100:+.1f} 보유 {t.n.mean():.1f}일 아무날 {b[1]:.0%} {b[0]*100:+.1f} t{(t.r.mean()-b[0])/(t.r.std()/np.sqrt(len(t))):.1f} |", " | ".join(f(p) for p in P))
SO = W.SO
for n, D in (("속슬", SO), ("티큐", K.E["QQQ"]), ("SPY3배", K.E["SPY"])): s, x = sig(D); line(n + " A", D, K.go(D, s, x)); line(n + " B", D, K.go(D, s, x, scale=True))
s, x = sig(SO); d = W.run(SO, s, x, delay=True); d = d[d.d >= "2000"]; line("속슬 A 다음날 시가", SO, d); t = K.go(SO, s, x); S = W.Z["SOXL"].c; q = t[t.d >= S.index[0]]; r = np.array([S[e] / S[a] - 1.002 for a, e in zip(q.d, q.e)]); print("실제 속슬 2010~ A", len(q), f"{(r>0).mean():.0%} {r.mean()*100:+.2f}% 최악 {r.min()*100:.0f}% (합성 {q.r.mean()*100:+.2f}%)"); y = t.groupby(t.d.dt.year).r.sum(); print("플러스 해", (y > 0).sum(), "/", len(y), {k: round(v * 100) for k, v in y.items()})
def eq(D, t, w, lev=3):
    g = pd.Series(0., D.index[D.index >= "2000"]); C = D.c.pct_change(); v = 1.; out = pd.Series(1., g.index); p = {a: e for a, e in zip(t.d, t.e)}; hold = None; val = 0.; cash = 1.
    for i in g.index:
        if hold is not None: val *= 1 + lev * C[i] - .01 / 252
        if hold is not None and i == hold: cash += val * .999; val = 0.; hold = None
        if i in p and hold is None: a = (cash) * w; cash -= a * 1.001; val = a; hold = p[i]
        out[i] = cash + val
    n = (out.index[-1] - out.index[0]).days / 365.25; return (out.iloc[-1]) ** (1 / n) - 1, (out / out.cummax() - 1).min()
for n, tt in (("기본 RSI2<10", K.R["SOXX"]["기본"]), ("A", t)): print(n, "계좌 비중별 연수익/최대낙폭", {f"{w:.0%}": "{:.1%} / {:.0%}".format(*eq(SO, tt, w)) for w in (1., .5, .3, .2)})
print("== 처음 보는 ETF 10개"); A, B, base, pos = [], [], [], 0
for k in "XBI IBB KRE XRT XHB OIH IYR IYT VUG VTV".split():
    D = K.get(k); s, x = sig(D); a, b = K.go(D, s, x), K.go(D, s, x, scale=True); A.append(a); B.append(b); base.append(W.rnd(D, a)[0] * len(a)); pos += a.r.mean() > 0; print("  ", k, D.index[0].year, f(a), "| 나눠", f(b))
A, B = pd.concat(A), pd.concat(B); print("합계 A", f(A), f"최악 {A.r.min()*100:.0f}% 아무 날 {sum(base)/len(A)*100:+.2f}% 평균 플러스 {pos}/10 | B", f(B), f"최악 {B.r.min()*100:.0f}% | 최근2년 A", f(A[A.d >= '2024-12-22']))
c = SO.c; print("지금", c.index[-1].date(), "속스", round(c.iloc[-1], 2), "RSI2", round(K.rsi2(c).iloc[-1], 1), "200일선", round(c.rolling(200).mean().iloc[-1], 2), "5일선", round(c.rolling(5).mean().iloc[-1], 2), "마지막 A", t.tail(4)[["d", "e", "r"]].values.tolist())
