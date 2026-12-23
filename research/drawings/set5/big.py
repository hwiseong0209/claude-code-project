"""가운데 캔들 > 양옆 두 캔들 합. 크기 = 몸통 또는 꼬리까지(고-저). 강세 FVG 롱(전체 / 지지대), 약세 FVG 숏"""
import sys, numpy as np, pandas as pd
SP, part = sys.argv[1], sys.argv[2]; sys.argv = ["x", SP, "none"]; sys.path.insert(0, f"{SP}/sf"); import rob as B; R = B.R; base = R.signals
def size(W, how): return (W.c - W.o).abs().values if how == "몸통" else (W.h - W.l).values
def patch(how, f, neg=False):
    def g(D, W, S, kind, mn=.005):
        z = size(W, how); return [q for q in base(D, W, S, kind, mn) if (z[q[4]] > f * (z[q[4]-1] + z[q[4]+1])) != neg]
    R.signals = g if how else base
empty = {k: [[] for _ in range(len(B.DT[k][1]))] for k in B.KS}
V = [(None, 0, False, "조건 없음"), ("몸통", 1, False, "몸통 기준"), ("꼬리까지", 1, False, "꼬리까지 기준"), ("몸통", 1, True, "몸통 기준 미달")]
if part == "long":
    for h, f, neg, nm in V:
        patch(h, f, neg); x = B.allk(empty, kind="N"); x["v"] = nm; print(B.show("[전체 FVG 롱] " + nm, x)); print(B.show("    2013~", x[x.d >= "2013"])); print(B.show("    2000~2012", x[x.d < "2013"])); print(B.show("    나스닥", x[x.t == "IXIC"])); print(B.show("    나스닥 2013~", x[(x.t == "IXIC") & (x.d >= "2013")])); o = x[x.d < "2000"]; print(f"    90~99 {len(o)}번 {(o['가까운']>0).mean():.0%} {o['가까운'].mean()*100:+.1f} 아무날 {o['r가까운'].mean()*100:+.1f}")
if part == "sup":
    S = B.mk(.015, 3, "모두", "둘")
    for h, f, neg, nm in V[:3]: patch(h, f, neg); x = B.allk(S, kind="A"); print(B.show("[지지대 FVG 롱] " + nm, x)); print(B.show("    2013~", x[x.d >= "2013"])); print(B.show("    나스닥", x[x.t == "IXIC"]))
if part == "f":
    for f in (.7, 1.5, 2): patch("몸통", f); x = B.allk(empty, kind="N"); print(B.show(f"[전체 롱] 몸통 {f}배", x)); print(B.show("    2013~", x[x.d >= "2013"]))
if part == "short":
    src = open(f"{SP}/set4/fvg_us.py").read(); a = "if sd * (near / far - 1) <= mn: continue"; assert a in src
    src = src.replace(a, a + "\n        if BIG and not Z[BIG](W)[i] > Z[BIG](W)[i-1] + Z[BIG](W)[i+1]: continue"); src = src[:src.index("if __name__")]; g = {"Z": {k: (lambda W, k=k: size(W, k)) for k in ("몸통", "꼬리까지")}, "BIG": None}; exec(src, g)
    for b in (None, "몸통", "꼬리까지"):
        g["BIG"] = b; T = {k: g["go"](g["X"][k], -1, ("첫캔들", False)) for k in g["X"]}; al = pd.concat(T.values())
        for lab, x in (("5개 합", al), ("5개 합 2013~", al[al.d >= "2013"]), ("나스닥", T["IXIC"])): print(f"[숏] {b or '조건 없음'} {lab} {len(x)}번 {(x.pnl>0).mean():.0%} {x.pnl.mean()*100:+.1f} (제외2 {x.pnl.sort_values()[:-2].mean()*100:+.1f}) 아무날 {x.rw.mean():.0%} {x.rb.mean()*100:+.1f}")
