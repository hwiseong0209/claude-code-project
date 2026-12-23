"""하락선 돌파 롱: 돌파 순간 바로 위(0~5%)에 깨진 지지선이 있으면?"""
import sys, io, contextlib, runpy, numpy as np, pandas as pd
SP = sys.argv[1]; sys.argv = ["x", SP, "0.001"]
with contextlib.redirect_stdout(io.StringIO()): g = runpy.run_path(f"{SP}/tp/flip3.py")
R, W, LN, dates, wk = (g[k] for k in ("R", "W", "LN", "dates", "wk")); CW = W.c.values
# 깨진 지지선: 최근 78주 안에 주봉 종가로 -1% 깨진 v5 선을 모두 연장
brk = [(LN[t][0], LN[t][1], t) for t in range(61, len(W)) if LN[t] is not None and CW[t] < (LN[t][0] * t + LN[t][1]) * .99]
def over(d, lvl):
    i = dates.get_loc(d); t = wk[i]; b = t + (dates[i] - W.index[t]).days / 7
    return any(0 <= (m * b + c) / lvl - 1 <= .05 for m, c, u in brk if t - 78 <= u < t)
for rule in ("전고점", "보유"):
    y = R[(R.type == "하락선") & (R.rule == rule) & (R.buf == 0.01) & R.lg.notna() & (R.d0 >= "2000")].drop_duplicates("db").copy()
    y["over"] = [over(d, g["C"][dates.get_loc(d)]) for d in y.db]
    print(rule, y.groupby("over").lg.agg(n="size", win=lambda v: (v > 0).mean(), mean="mean", median="median").round(3).to_dict("index"))
