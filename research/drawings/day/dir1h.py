import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import eng as E
X = pd.read_pickle(f"{SP}/day/bars5.pkl"); x = pd.read_pickle(f"{SP}/day/two.pkl"); x = x[x.touch & x.iv.isin(["5m", "10m", "15m"])].copy(); T = ("닿으면", "종가")
for n in (20, 50, 200):
    r = pd.Series(index=x.index, dtype=float)
    for t in x.tk.unique():
        D = X[(t, "60mx")]; s = np.sign(D.c - D.c.rolling(n).mean()); s.index = s.index + pd.Timedelta(hours=1); q = x.index[x.tk == t]; r[q] = s.values[s.index.searchsorted(pd.DatetimeIndex(x.d[q]), side="right") - 1]
    x[f"h{n}"] = r * x.sd > 0
for l, b in (("오더블럭<=FVG, 지지저항, 겹침", (x.cap == 1) & (x.cnt >= 3) & x.strict), ("+같은색", (x.cap == 1) & (x.cnt >= 3) & x.strict & x.three), ("크기 제한 없음, 지지저항, 겹침", (x.cap == 99) & (x.cnt >= 3) & x.strict), ("오더블럭<=FVG, 지지저항", (x.cap == 1) & (x.cnt >= 3))):
    for n in (20, 50, 200): print(l, f"| 1시간봉 {n}선 같은 방향", E.g(x[b & x[f'h{n}']].reset_index(drop=True), T), "| 반대", E.g(x[b & ~x[f'h{n}']].reset_index(drop=True), T))
