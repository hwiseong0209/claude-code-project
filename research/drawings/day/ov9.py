import sys, io, contextlib, numpy as np, pandas as pd; SP = sys.argv[1]; src = open(f"{SP}/day/more9.py").read(); a = src.index('for l, m in (("캔들갭"')
with contextlib.redirect_stdout(io.StringIO()): exec(src[:a])
y["R"] = y["깊닿"] * 300 + .4; y["rR"] = y["r깊닿"] * 300 + .4; q = dd(y[~y.real & (y.dist < 0)]); q["fv"] = (q.top - q.bot).abs() / q.px * 100; q["ov"] = -q.dist
print(q.assign(s=q.sig.dt.tz_convert("Asia/Seoul").dt.strftime("%y-%m-%d %H:%M"))[["iv", "sd", "s", "ov", "size", "fv", "trend", "cnt", "three", "full", "same", "miss", "trim"]].round(2).to_string())
q.to_pickle(f"{SP}/day/ov9.pkl")
