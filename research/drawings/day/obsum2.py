import sys, numpy as np, pandas as pd
sys.argv = [sys.argv[0], sys.argv[1]]; import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open(f"{sys.argv[1]}/day/obsum.py").read())
def g(y, t):
    q = nolap(y, t)
    if len(q) < 4: return f"{len(q)}번"
    c = (q[t] - q["r" + t]).groupby(q.day).mean(); d = q[t].groupby(q.day).mean(); return f"{len(q)}번/{len(d)}일 {(q[t]>0).mean():.0%} {q[t].mean()*100:+.2f} ({q['r'+t].mean()*100:+.2f}) 날짜평균 {d.mean()*100:+.2f} t{c.mean()/c.std()*len(c)**.5:.1f}"
x["sr"] = x.ov | x.bk; T4 = ("나눠고점", "한번고점", "한번2배")
for iv in ("5m", "15m", "60m"):
    print("=====", iv, "20종목 합침 (같은색+추세+틈1배↑)")
    b = x[(x.iv == iv) & x.three & x.trend & (x.gap >= 1)]
    for sd, nm in ((1, "롱"), (-1, "숏"), (0, "둘다")):
        z = b if sd == 0 else b[b.sd == sd]
        for a, q in (("지지저항O 오더블럭O", z[z.sr & z.ob]), ("지지저항O 오더블럭X", z[z.sr & ~z.ob]), ("지지저항X 오더블럭O", z[~z.sr & z.ob]), ("지지저항X 오더블럭X", z[~z.sr & ~z.ob])): print(f"  {nm} {a}: " + " | ".join(t + " " + g(q, t) for t in T4))
print("===== 전부 겹친 자리, 기준 바꾸기 (둘다, 한번고점)")
for iv in ("5m", "15m", "60m"):
    z = x[(x.iv == iv) & x.three & x.trend & x.sr & x.ob]
    for lab, q in (("틈.5", z), ("틈1", z[z.gap >= 1]), ("틈1.5", z[z.gap >= 1.5]), ("틈2", z[z.gap >= 2]), ("몸통2", z[(z.gap >= 1) & (z.sz >= 2)]), ("몸통3", z[(z.gap >= 1) & (z.sz >= 3)]), ("정규장", z[(z.gap >= 1) & z.reg]), ("장외", z[(z.gap >= 1) & ~z.reg])): print(iv, lab, g(q, "한번고점"), "||", g(q, "한번2배"))
    q = z[z.gap >= 1].sort_values("d"); m = q.d.iloc[len(q)//2] if len(q) else None; print(iv, "앞 절반", g(q[q.d < m], "한번고점"), "| 뒤", g(q[q.d >= m], "한번고점"))
s = x[(x.tk == "SOXL") & x.three & x.trend & x.ob & (x.gap >= 1)]; print(s.sort_values("d")[["iv", "sd", "sig", "d", "bot", "top", "st", "near", "gap", "sz", "sr", "obA", "obB", "한번고점", "한번2배"]].assign(sig=lambda a: [t.strftime("%m-%d %H:%M") for t in a.sig], d=lambda a: [t.strftime("%m-%d %H:%M") for t in a.d]).round(3).to_string())
