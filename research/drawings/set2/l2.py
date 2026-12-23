import sys, numpy as np, pandas as pd
SP = sys.argv[1]; q = pd.read_pickle(f"{SP}/set2/pool.pkl")[5]; x = q["x"]; L, C = x.l.values, x.c.values; n = len(x); r = [z for z in q["ls"] if z[0] == "깨진"][0][1]; print("내 선 점", r[2], round(L[r[2]]), r[3], round(L[r[3]]))
lows = [i for i in range(4, n-4) if L[i] == L[i-4:i+5].min()]; print("스윙 저점", [(i, round(L[i])) for i in lows if i > r[2] - 80])
a = min((i for i in lows if r[2] - 60 < i < r[2]), key=lambda i: L[i]); pts = [a, r[2], r[3]]
for i, j in ((a, r[3]), (a, r[2])):
    m = (L[j] - L[i]) / (j - i); f = lambda k: L[i] + m * (k - i); print((i, j), "끝값", round(f(n-1)), f"{f(n-1)/C[-1]-1:+.1%}", "각 저점", [f"{L[k]/f(k)-1:+.1%}" for k in pts], "종가 아래", [k for k in range(j+1, n) if C[k] < f(k)][:1], "다시 위", [k for k in range(r[3]+20, n) if C[k] >= f(k)][-8:])
