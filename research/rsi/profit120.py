import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/rsi"); from profit import run, g, FEE
def anyb(b, sell, stop):
    r, c, l, o, h = b.r.values, b.c.values, b.l.values, b.o.values, b.trd.values; n = len(b); R = []
    for i in range(15, n - 60):
        if not h[i]: continue
        p = c[i]; x = None
        for j in range(i + 1, n):
            if l[j] <= p * (1 - stop): x = min(o[j], p * (1 - stop)); break
            if h[j] and r[j] >= sell and c[j] / p - 1 - FEE > 0: x = c[j]; break
        R.append((x if x else c[-1]) / p - 1 - FEE)
    return np.array(R)
for H in (2, 4):
    b = pd.read_pickle(f"{SP}/rsi/b{H}.pkl"); print("#####", H * 60, "분"); K = {}
    for nm, k in (("기존 45", dict(sell=45, profit=False)), ("40만", dict(sell=40, profit=False)), ("수익+40", dict()), ("수익+45", dict(sell=45))) if H == 2 else ():
        for st in (None, .2, .3): t, eq = run(b, stop=st, **k); K[nm, st] = t; print(f"{nm:7s} 손절 {st}", g(t, eq))
    if H == 2:
        for bu in (20, 25, 28): t, eq = run(b, buy=bu, stop=.2); print(f"  매수 {bu} 수익+40 손절 .2", g(t, eq))
        kt = lambda s: (s + pd.Timedelta(hours=2)).dt.tz_localize("America/New_York").dt.tz_convert("Asia/Seoul").dt.strftime("%y-%m-%d %H시")
        for st in (None, .2): t = K["수익+40", st]; w = t.assign(산때=kt(t.d), 판때=kt(t.e), 일=((t.e - t.d).dt.total_seconds() / 86400).round(1)); w[["r", "lo"]] = (w[["r", "lo"]] * 100).round(1); print("손절", st); print(w[(w.일 > 8) | w.stop | w.open][["산때", "판때", "p", "x", "r", "lo", "일", "stop", "open"]].round(2).to_string())
        for nm, st in (("기존 45", None), ("수익+40", None), ("수익+40", .2)): t = K[nm, st]; ym = t.d.dt.strftime("%Y-%m"); print(nm, st, " / ".join(f"{a[2:]} {len(q)}번 {(q > 0).mean():.0%} {q.mean():+.1%}" for a, e in (("2024-12", "2025-06"), ("2025-07", "2025-12"), ("2026-01", "2026-06"), ("2026-07", "2026-12")) for q in [t.r[(ym >= a) & (ym <= e)]]))
    a = anyb(b, 40, .2); t, _ = run(b, stop=.2); rng = np.random.default_rng(3); sim = rng.choice(a, (5000, len(t))).mean(1); print("아무 봉에서나 사서 수익+40/-20%", f"{(a > 0).mean():.0%} {a.mean():+.1%}", "| 규칙", f"{t.r.mean():+.1%}", "이보다 좋은 경우", f"{(sim >= t.r.mean()).mean():.1%}")
