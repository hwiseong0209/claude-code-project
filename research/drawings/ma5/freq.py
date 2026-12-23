import sys, io, contextlib, numpy as np, pandas as pd; SP = sys.argv[1]
src = open(f"{SP}/ma5/nolimit.py").read().split("q.__exit__")[0]; exec(src); runS = ns["run"]
R = {}
for t in (.02, .03, .04, .05): HD = HDs["막힌 선 다 뚫을 때까지"]; a = runL(t, 2, "2021-12-22", True); a["g"] -= .0008; R["속슬", t] = a; HD = HDs["없음"]; a = runL(t, 2, "2021-12-22", True); a["g"] -= .0008; R["속슬(쉬기 없음)", t] = a
for t in (.03, .04, .05, .06): R["SOXS", t] = runS(t, 1, "2021-12-22")
q.__exit__(None, None, None); A = pd.Timestamp("2026-04-01")
def L(r): return f"{len(r):3d}번 {(r>0).mean():.0%} {r.mean():+.1%}" if len(r) else "0번"
def yr(a): return {int(y): (len(z), f"{z.mean():+.1%}") for y, z in a.g.groupby(a.d.dt.year)}
for (n, t), a in R.items(): b = a[a.d >= A]; print(f"{n:9s} {t:.0%} | 5년 {L(a.g)} 최악 {a.g.min():.0%} 월 {len(a)/60:.1f}번 | 4월~ {L(b.g)} 월 {len(b)/8.75:.1f}번 | 해별 {yr(a)}")
def mix(tl, ts, nm="속슬"):
    Z = pd.concat([R[nm, tl].assign(k="L"), R["SOXS", ts].assign(k="S")]).sort_values("e"); b = Z[Z.d >= A]; e = (1 + Z.g / 3).cumprod(); print(f"합치기 {nm}{tl:.0%}+SOXS{ts:.0%}: 5년 {L(Z.g)} 월 {len(Z)/60:.1f}번, 1/3씩 연 {e.iloc[-1]**.2-1:.0%} 낙폭 {(e/e.cummax().clip(lower=1)-1).min():.0%}, 최근1년 빼면 연 {((1+Z.g[Z.e<'2025-12-22']/3).prod()**.25-1):.0%} | 4월~ {L(b.g)} 월 {len(b)/8.75:.1f}번 이길때 {b.g[b.g>0].mean():+.1%} 질때 {b.g[b.g<=0].mean():+.1%} 최악 {b.g.min():.0%}"); return b
b = mix(.04, .05); mix(.03, .04); mix(.02, .03); mix(.04, .05, "속슬(쉬기 없음)"); mix(.03, .04, "속슬(쉬기 없음)"); print(b[["k", "d", "e", "g"]].assign(g=lambda z: (z.g * 100).round(1)).to_string(index=False)); print("월별", b.groupby(b.d.dt.strftime("%y-%m")).size().to_dict(), "마지막 자료", X.index[-1].date())
