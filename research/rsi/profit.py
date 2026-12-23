"""SOXL 240분 RSI: 수익권 + RSI 기준을 같이 만족할 때만 매도."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; FEE = .002
def run(b, buy=30, sell=40, profit=True, stop=None):
    r, c, l, o, h = b.r.values, b.c.values, b.l.values, b.o.values, b.trd.values; T, i, n, armed = [], 15, len(b), True; eq = np.ones(n); cash = 1.
    while i < n:
        if r[i] > buy: armed = True
        if armed and r[i] <= buy and h[i]:
            p = c[i]; j = i + 1; out = None; lo = p; st = False
            while j < n:
                if stop and l[j] <= p * (1 - stop): out = min(o[j], p * (1 - stop)); lo = min(lo, out); st = True; break
                lo = min(lo, l[j])
                if h[j] and r[j] >= sell and (not profit or c[j] / p - 1 - FEE > 0): out = c[j]; break
                j += 1
            jj = min(j, n - 1); x = out if out else c[-1]; eq[i:jj + 1] = cash * (c[i:jj + 1] / p); cash *= x / p - FEE; eq[jj:] = cash
            T.append(dict(i=i, j=jj, d=b.index[i], e=b.index[jj], p=p, x=x, open=out is None, stop=st, r=x / p - 1 - FEE, lo=lo / p - 1)); armed = not st; i = j + 1; continue
        i += 1
    return pd.DataFrame(T), eq
def g(t, eq=None):
    v = t.r; hd = (t.e - t.d).dt.total_seconds() / 86400; s = f"{len(t):3d}번 {(v > 0).mean():4.0%} 평균 {v.mean():+.1%} 이길때 {v[v > 0].mean():+.1%} 질때 {v[v <= 0].mean():+.1%} 최악 {v.min():+.0%} 산뒤최저 {t.lo.min():+.0%} 보유 {hd.median():.1f}일/최장 {hd.max():.0f} 못판것 {t.open.sum()}"
    return s + (f" | 전부넣기 {eq[-1] - 1:+.0%} 낙폭 {(eq / np.maximum.accumulate(eq) - 1).min():+.0%}" if eq is not None else "")
if __name__ == "__main__":
    b = pd.read_pickle(f"{SP}/rsi/b4.pkl"); R = {}
    for nm, k in (("기존 45", dict(sell=45, profit=False)), ("40만", dict(sell=40, profit=False)), ("수익+40", dict()), ("수익+35", dict(sell=35)), ("수익+45", dict(sell=45)), ("수익+50", dict(sell=50))):
        for st in (None, .2, .3): t, eq = run(b, stop=st, **k); R[nm, st] = t; print(f"{nm:7s} 손절 {st}", g(t, eq))
    kt = lambda s: (s + pd.Timedelta(hours=4)).dt.tz_localize("America/New_York").dt.tz_convert("Asia/Seoul").dt.strftime("%y-%m-%d %H시")
    for st in (None, .2): t = R["수익+40", st]; w = t.assign(산때=kt(t.d), 판때=kt(t.e), 일=((t.e - t.d).dt.total_seconds() / 86400).round(1)); w[["r", "lo"]] = (w[["r", "lo"]] * 100).round(1); print("손절", st); print(w[(w.일 > 6) | w.stop | w.open][["산때", "판때", "p", "x", "r", "lo", "일", "stop", "open"]].round(2).to_string())
    for st in (None, .2):
        for nm in ("기존 45", "수익+40"): t = R[nm, st]; ym = t.d.dt.strftime("%Y-%m"); print(nm, "손절", st, " / ".join(f"{a[2:]} {len(q)}번 {(q > 0).mean():.0%} {q.mean():+.1%}" for a, e in (("2024-12", "2025-06"), ("2025-07", "2025-12"), ("2026-01", "2026-06"), ("2026-07", "2026-12")) for q in [t.r[(ym >= a) & (ym <= e)]] if len(q)))
    a, q = R["기존 45", None].set_index("d"), R["수익+40", None].set_index("d"); k = a.index.intersection(q.index); print("같은 날 산", len(k), "기존", f"{a.r[k].mean():+.1%}", "새", f"{q.r[k].mean():+.1%}", "| 기존에 진 날", [(f"{x:%y-%m-%d}", f"{a.r[x]:+.0%}", f"{q.r[x]:+.1%}", f"{(q.e[x] - x).days}일") for x in k if a.r[x] <= 0]); print("새 방식이라 놓친 매수", len(a.index.difference(q.index)))
