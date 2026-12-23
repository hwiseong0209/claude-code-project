import sys, numpy as np, pandas as pd
SP = sys.argv[1]; A = pd.read_pickle(f"{SP}/mine/after.pkl"); x, T = A["x"], A["T"]; K = pd.read_pickle(f"{SP}/mine/key.pkl"); s = K["s"]; F = .001; H, L, C = x.h.values, x.l.values, x.c.values; idx = x.index; E = 169
ln = lambda v, a, b: (lambda i: v[a] + (v[b] - v[a]) / (b - a) * (i - a)); bk, dn = ln(L, 52, 120), ln(H, 4, 131); top = H[4]; net = lambda p, q: q * (1 - F) / (p * (1 + F)) - 1
TQ, SQ = T["TQQQ"].c, T["SQQQ"].c; at = lambda S, k, i, px: S[idx[i-1]] * (1 + k * (px / C[i-1] - 1))
p0 = SQ[idx[E]]
for b in (0, .01, .02):
    i = next(k for k in range(E + 1, len(x)) if H[k] > top * (1 + b)); print(f"숏(7/29 종가) 컷 ①+{b:.0%}: {idx[i].date()} {net(p0, at(SQ, -3, i, max(x.o.iloc[i], top*(1+b))))*100:+.1f}%")
i = E + 1; f = at(TQ, 3, i, top); j = next(k for k in range(i + 1, len(x)) if L[k] <= top * .99); print("돌파 롱 8/1, -1% 컷", idx[j].date(), f"{net(f, at(TQ, 3, j, min(x.o.iloc[j], top*.99)))*100:+.1f}%")
i = next(k for k in range(E + 1, len(x)) if L[k] <= bk(k)); f = at(TQ, 3, i, bk(i)); ph = H[E:i].max(); j = next(k for k in range(i + 1, len(x)) if H[k] >= ph); lo = min(L[i:j+1]); print("② 첫 닿음", idx[i].date(), round(bk(i), 1), "직전 고점", round(ph, 1), "도달", idx[j].date(), f"TQQQ {net(f, at(TQ, 3, j, max(x.o.iloc[j], ph)))*100:+.1f}% | 사이 최저 {lo:.1f} ({lo/bk(i)-1:+.1%}), TQQQ 종가 최저 {min(net(f, TQ[idx[k]]) for k in range(i, j+1))*100:+.1f}% | ③ {dn(i):.0f}까지 {lo/dn(i)-1:+.1%}")
print("13주 안 ③ 최근접", min((L[k] / dn(k) - 1, idx[k].date()) for k in range(E + 1, E + 66))); print("8/2 저점", L[E+2], f"{L[E+2]/top-1:+.1%}", "②", bk(E+2))
D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl"); w = D.h["2015-01-01":"2015-11-24"]; print("화면 밖 고점", w.idxmax().date(), round(w.max(), 1), "→ 단위 바꾸면", round(w.max() * s, 1), f"①보다 {w.max()*s/top-1:+.1%}", "| 2000년 고점", round(D.h["2000-01-01":"2001-01-01"].max(), 1), round(D.h["2000-01-01":"2001-01-01"].max() * s, 1))
print("그 고점 돌파일", next(idx[k].date() for k in range(E + 1, len(x)) if H[k] > w.max() * s), "8/8 고점", H[E+6], "| 롱 7/29 -4% 손절: 최고 종가", (TQ[idx[E+1]:idx[E+65]].max() * .999 / (TQ[idx[E]] * 1.001) - 1) * 100, "13주 끝", net(TQ[idx[E]], TQ[idx[E+65]]) * 100, "최저 지수", L[E+1:E+66].min() / C[E] - 1)
