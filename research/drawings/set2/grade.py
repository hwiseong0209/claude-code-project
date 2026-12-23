"""롱 채점: 일봉으로 따라감. 한꺼번에(지금 종가) / 3분할(지금, 선+1.5%, 선). 손절 선-2% 장중(갭이면 시가), 익절 위 선 장중. 수수료 뺌."""
import sys, numpy as np, pandas as pd
SP, num, days = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); q = pd.read_pickle(f"{SP}/set2/sent.pkl")[num]; e, s = q["e"], q["s"]; N = 260
D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["1995-01-01":]; W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna(); end = W.index[e-1]; X = D * s
V = lambda z, d: z[1][0] + z[1][1] * (N - 1 + (d - end).days / 7 - z[1][2]); up = [z for z in q["ls"] if z[0] != "지지"][0]; dn = [z for z in q["ls"] if z[0] == "지지"][0]
A = X[X.index > end].iloc[:days]; P = X.c.shift(1); c0 = X.c[:end].iloc[-1]; print("끝난 주", end.date(), "종가", round(c0), "실제", round(c0 / s))
T = pd.Series(1.0, index=X.index); lev = lambda d, px: 1 + 3 * (px / P[d] - 1)
def run(split, stop=.02):
    v = 1.0; pos = [(1.0, 1/3 if split else 1.0)]; log = [("산 곳", end.date(), round(c0), "1/3" if split else "전부")]; tq = 1.0
    for d, r in A.iterrows():
        S, U = V(dn, d) * (1 - stop), V(up, d); prev = tq
        if split:
            for k, f in ((1, 1.015), (2, 1.0)):
                if len(pos) == k and r.l <= V(dn, d) * f: px = min(r.o, V(dn, d) * f); pos.append((prev * lev(d, px), 1/3)); log.append(("추가", d.date(), round(px), "1/3"))
        out = None
        if r.l <= S: out = ("손절", min(r.o, S))
        elif r.h >= U: out = ("익절", max(r.o, U))
        tq = prev * lev(d, r.c)
        if out: q_ = prev * lev(d, out[1]); log.append((out[0], d.date(), round(out[1]))); break
    else: q_ = tq; log.append(("보유 중", d.date(), round(r.c)))
    w = sum(k for _, k in pos); return round(sum(k * (q_ * .999 / (p * 1.001) - 1) for p, k in pos) * 100, 1), round(w, 2), log
for sp in (False, True): print("3분할" if sp else "한꺼번에", run(sp))
wk = A.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna()
for d, r in wk.iterrows(): print(d.date(), f"시 {r.o:,.0f} 고 {r.h:,.0f} 저 {r.l:,.0f} 종 {r.c:,.0f} | 아래 {V(dn,d):,.0f} (저 {r.l/V(dn,d)-1:+.1%}) 위 {V(up,d):,.0f} (고 {r.h/V(up,d)-1:+.1%})")
