import sys, runpy, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
SP = sys.argv[1]; g = runpy.run_path(f"{SP}/mine/pick.py", run_name="x"); x = pd.read_pickle(f"{SP}/mine/x.pkl"); n = len(x)
fig, ax = plt.subplots(figsize=(14, 7.5), dpi=100)
for i in range(n):
    r = x.iloc[i]; c = "#00b894" if r.c >= r.o else "#ec4647"; ax.vlines(i, r.l, r.h, color=c, lw=1); ax.add_patch(plt.Rectangle((i-.36, min(r.o, r.c)), .72, max(abs(r.c-r.o), r.c * .0004), color=c))
ax.set_xlim(-1, n + 8); ax.set_xticks(range(0, n, 10)); ax.grid(color="#eee"); fig.tight_layout(); fig.savefig(f"{SP}/mine/raw.png")
c = x.c.iloc[-1]; print("마지막", n - 1, x.iloc[-1].round(1).to_dict())
for z in sorted(g["cands"](x), key=lambda z: abs(z[3] / c - 1)): print(z[0], z[1], z[2], f"지금 {z[3]:.1f} ({z[3]/c-1:+.1%}) 닿음 {z[4]} 깨짐 {z[5]}")
print(x.iloc[-14:].round(1).to_string())
