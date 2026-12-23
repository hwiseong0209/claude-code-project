"""지지선: 선에 닿아 있는 저점이 2개냐 3개 이상이냐 (자리 시작 시점 정보만). 손절 -2%, 혼합-보유, 수수료 뺌"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; s = open(f"{SP}/tp/lab5_0.98.py").read(); s = s[:s.index("S = setups()")].replace("w * (q / p - 1)", "w * (q * .999 / (p * 1.001) - 1)"); g = {"__name__": "x"}; exec(s, g)
D, W, LN, wk = g["D"], g["W"], g["LN"], g["wk"]; L = W.l.values; sw = [i for i in range(4, len(L)-4) if L[i] == L[i-4:i+5].min()]; rows = []
for i in g["setups"]():
    t = wk[i]; m, c, a, tc = LN[t]; r = dict(d=D.index[i], pnl=g["trade"](i, "혼합-보유")[0])
    for tol in (.01, .015, .02, .03): r[f"n{tol}"] = sum(1 for k in sw if a <= k <= t - 5 and abs(L[k] / (m * k + c) - 1) <= tol)
    rows.append(r)
R = pd.DataFrame(rows)
for nm, A, B in (("2000~", "2000", "2099"), ("2013~", "2013", "2099"), ("86~99", "1986", "1999-12-31")):
    x = R[(R.d >= A) & (R.d <= B)]
    for tol in (.01, .015, .02, .03):
        o = []
        for nm2, y in (("2점", x[x[f"n{tol}"] <= 2]), ("3점+", x[x[f"n{tol}"] >= 3])): o.append(f"{nm2} {len(y)}번 {(y.pnl>0).mean():.0%} {y.pnl.mean()*100:+.1f} (최고2제외 {y.pnl.sort_values()[:-2].mean()*100:+.1f})")
        print(nm, f"오차 {tol:.1%}", " | ".join(o))
