import sys, io, contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open(f"{sys.argv[1]}/day/obsum2.py").read())
for iv in ("5m", "15m", "60m"):
    b = x[(x.iv == iv) & x.three & x.trend & (x.gap >= 1) & x.sr]
    for l, q in (("OB", b[b.ob]), ("OB없음", b[~b.ob]), ("OB 속슬", b[b.ob & (b.tk == "SOXL")]), ("OB 롱", b[b.ob & (b.sd == 1)]), ("OB 숏", b[b.ob & (b.sd == -1)])):
        for t in ("한번고점", "나눠고점"):
            y = nolap(q, t); v = y[t] * 100; print(iv, l, t, len(y), f"{(v>0).mean():.0%} 평균 {v.mean():+.2f} 이길때 {v[v>0].mean():+.2f} 질때 {v[v<=0].mean():+.2f} 최악 {v.min():+.1f} 아무때 {y['r'+t].mean()*100:+.2f}")
