import sys, io, contextlib, numpy as np, pandas as pd
SP = sys.argv[1]; src = open(f"{SP}/set2/grade.py").read(); sys.argv = ["x", SP, "1", "130"]; g = {}
with contextlib.redirect_stdout(io.StringIO()): exec(src, g)
run, V, up, dn, A, X, P, end = (g[k] for k in ("run", "V", "up", "dn", "A", "X", "P", "end"))
print("손절 1%:", run(False, .01), run(True, .01)); keep = up[1]; up_far = (up[0], (1e9, 0.0, 0, 0)); g["up"] = up_far
print("안 팔고 보유(손절 2%):", run(False), run(True)); g["up"] = up
print("일별:"); [print(d.date(), f"시 {r.o:,.0f} 고 {r.h:,.0f} 저 {r.l:,.0f} 종 {r.c:,.0f} 위선 {V(up,d):,.0f} 고/위 {r.h/V(up,d)-1:+.1%} 저/아래 {r.l/V(dn,d)-1:+.1%}") for d, r in A.iloc[:32].iterrows() if d.day in (14,15,16) or d >= pd.Timestamp("2008-08-07")]
# 남은 문제끼리 답이 비치는지: 한 구간의 뒤 26주가 다른 구간 화면 안에 들어가는지 (날짜는 안 찍음)
Q = pd.read_pickle(f"{SP}/set2/sent.pkl"); E = {n: q["e"] for n, q in Q.items()}
for a in (2, 3):
    for b in (1, 2, 3):
        if a != b: print(f"{a}번의 뒤가 {b}번 그림에 보임:", bool(E[b] - 260 < E[a] + 26 and E[a] < E[b]))
S1 = pd.read_pickle(f"{SP}/set1/sent.pkl")
