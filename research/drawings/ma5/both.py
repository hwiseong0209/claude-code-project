import sys, io, contextlib, numpy as np, pandas as pd; SP = sys.argv[1]; q = contextlib.redirect_stdout(io.StringIO()); q.__enter__(); a = open(f"{SP}/ma5/soxl.py").read().split("def eq")[0]; exec(a); LG = run(.04, 2, "2021-12-22", True); LG["g"] -= .0008; b = open(f"{SP}/ma5/soxs.py").read().split("def eq")[0]; exec(b); SH = run(.05, 1, "2021-12-22"); q.__exit__(None, None, None)
LG["k"], SH["k"] = "속슬", "SOXS"; Z = pd.concat([LG, SH]).sort_values(["d"]).reset_index(drop=True); ov = sum(Z.d.iloc[i] < Z.e.iloc[:i].max() for i in range(1, len(Z))); print("겹치는 매매", ov, g(Z.g), f"1년 {len(Z)/5:.0f}번 보유 {Z.n.mean():.1f}일")
Z = Z.sort_values("e")
for w in (.2, .33, .5, 1.):
    e = (1 + w * Z.g).cumprod(); print(f"비중 {w:.0%}: 5년 {e.iloc[-1]-1:+.0%} 연 {(e.iloc[-1]**.2-1):.1%} 낙폭 {(e/e.cummax().clip(lower=1)-1).min():.0%} | 최근 1년 뺀 4년 연", f"{((1+w*Z.g[Z.e<'2025-12-22']).prod()**.25-1):.1%}", "해별", {y: f"{((1+w*z).prod()-1):+.0%}" for y, z in Z.g.groupby(Z.e.dt.year)})
c1 = Z.g.values; print("앞3년", g(Z.g[Z.d < "2024-12-22"]), "뒤2년", g(Z.g[Z.d >= "2024-12-22"])); f = sx.iloc[-1]; print("지금", sx.index[-1].date(), round(f.c, 2))
