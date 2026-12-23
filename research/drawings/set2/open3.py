import sys, io, contextlib, numpy as np, pandas as pd
SP = sys.argv[1]; src = open(f"{SP}/set2/grade.py").read(); sys.argv = ["x", SP, "3", "130"]; g = {}
with contextlib.redirect_stdout(io.StringIO()) as f: exec(src, g)
print(f.getvalue())
V, up, dn, A, P = (g[k] for k in ("V", "up", "dn", "A", "P")); t = A[A.h >= [V(up, d) for d in A.index]]; print("저항 첫 닿음", t.index[0].date() if len(t) else None); b = A[A.c >= [V(up, d) for d in A.index]]; print("종가 돌파", b.index[0].date() if len(b) else None)
z = A[A.l <= [V(dn, d) for d in A.index]]; print("지지선 첫 닿음", z.index[0].date() if len(z) else None)
