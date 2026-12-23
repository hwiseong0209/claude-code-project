"""240분 전체 방법 비교: 비중을 조절해 낙폭을 -24%로 맞춘 뒤 계좌 수익."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; b = pd.read_pickle(f"{SP}/rsi/b4.pkl"); rd = lambda f: open(f"{SP}/rsi/{f}.py").read().split("if __name__")[0]; dd = lambda e: (e / np.maximum.accumulate(e) - 1).min()
def load(f, reps):
    s = rd(f)
    for a, c in reps: assert a in s, (f, a); s = s.replace(a, c)
    d = {"F": 1.}; exec(s, d); return d
S = load("split2", [("K * (1 + val(c[j]))", "K * (1 + F * val(c[j]))"), ("K *= 1 + R", "K *= 1 + F * R"), ("K * (1 - FEE * P[0][1])", "K * (1 - F * FEE * P[0][1])")])
A = load("add26", [("K * (1 + val(c[j]))", "K * (1 + F * val(c[j]))"), ("K *= 1 + R", "K *= 1 + F * R"), ("K * (1 - FEE / 2)", "K * (1 - F * FEE / 2)")])
P = load("profit", [("cash * (c[i:jj + 1] / p)", "cash * (1 + F * (c[i:jj + 1] / p - 1))"), ("cash *= x / p - FEE", "cash *= 1 + F * (x / p - 1 - FEE)")])
px, rs = lambda v: dict(add=("px", v)), lambda v: dict(add=("rsi", v))
C = [("45 매도, 손절 없음(처음 질문)", P, "run", dict(sell=45, profit=False)), ("45 매도, -20%", P, "run", dict(sell=45, profit=False, stop=.2)), ("수익+40, 손절 없음", P, "run", {}), ("한 번에, 수익+40, -20%", S, "sim", {}), ("한 번에, 수익+45, -20%", P, "run", dict(sell=45, stop=.2)), ("한 번에, 수익+45, -30%", P, "run", dict(sell=45, stop=.3)), ("-5% 추매", S, "sim", px(.05)), ("-7% 추매", S, "sim", px(.07)), ("-10% 추매", S, "sim", px(.1)), ("RSI28 추매(조건 없음)", S, "sim", rs(28)), ("RSI25 추매(조건 없음)", S, "sim", rs(25)), ("나눠 팔기 45/본전", S, "sim", dict(s2=45, rest="even")), ("다음 봉 <30", A, "sim", {}), ("언제든 <30", A, "sim", dict(when="any")), ("언제든 26", A, "sim", dict(when="any", lv=26)), ("다음 봉+28", A, "sim", dict(lv=28)), ("다음 봉+27", A, "sim", dict(lv=27)), ("다음 봉+26", A, "sim", dict(lv=26)), ("다음 봉+25", A, "sim", dict(lv=25)), ("다음 봉, 손절 없이 7일", A, "sim", dict(stop=None, days=7)), ("다음 봉, 45 매도, 7일", A, "sim", dict(sell=45, days=7))]; O = []
for nm, d, fn, k in C:
    d["F"] = 1.; t, e = d[fn](b, **k); full, m = e[-1] - 1, dd(e); lo, hi = .02, 1.
    for _ in range(14): d["F"] = (lo + hi) / 2; e2 = d[fn](b, **k)[1]; lo, hi = (d["F"], hi) if dd(e2) > -.245 else (lo, d["F"])
    d["F"] = lo; e3 = d[fn](b, **k)[1]; r = t.r; O.append((nm, len(t), (r > 0).mean(), r.mean(), r.min(), full, m, lo, e3[-1] - 1, r[t.d.dt.strftime("%y-%m-%d") != "25-04-08"].mean(), r[t.d < "2025-12-20"].mean(), r[t.d >= "2025-12-20"].mean()))
D = pd.DataFrame(O, columns="방법 횟수 승률 평균 최악 계좌 낙폭 비중 맞춘계좌 큰거뺀평균 앞1년 뒤1년".split()).sort_values("맞춘계좌", ascending=False)
for c in "승률 최악 계좌 낙폭 비중 맞춘계좌".split(): D[c] = (D[c] * 100).round(0).astype(int)
for c in "평균 큰거뺀평균 앞1년 뒤1년".split(): D[c] = (D[c] * 100).round(2)
print(D.to_string(index=False))
