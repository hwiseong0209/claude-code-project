import sys, numpy as np, pandas as pd
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/sf"); import run as R
q = pd.read_pickle(f"{SP}/sf/sent.pkl")[10]; r, s = q["r"], q["s"]; D, W, LN = R.load(SP, r["t"]); i = r["i"]; c = W.iloc[i-1:i+2]
print(r["t"], "끝", q["end"].date(), "원래 가격 배율", round(s, 4)); print("몸통", ((c.c - c.o).abs() * s).round(1).tolist(), "꼬리까지", ((c.h - c.l) * s).round(1).tolist())
A = D[D.index > q["end"]].iloc[:130] * s; W2 = W.iloc[i+2:i+28] * s; f = lambda v: f"{v*s:,.0f}"
print("FVG", f(r["bot"]), f(r["top"]), "첫저점", f(r["st"]), "가까운 고점", f(r["near"]), "먼", f(r["far"]))
for nm, cond in (("FVG 위 닿음", A.l <= r["top"] * s), ("FVG 아래 닿음", A.l <= r["bot"] * s), ("첫 캔들 저점 깸", A.l <= r["st"] * s), ("지지대", A.l <= r["sup"][1] * s)): d = A.index[cond]; print(nm, d[0].date() if len(d) else "없음")
print("26주 최고", round(A.h.max()), A.h.idxmax().date(), "최저", round(A.l.min()), A.l.idxmin().date(), "마지막", round(A.c.iloc[-1])); print("가까운/먼 결과", round(r["가까운"] * 100, 1), round(r["먼"] * 100, 1), "진입", r["d"].date(), "몇 번 나눠", r["n"]); print(W2.round(0).to_string())
