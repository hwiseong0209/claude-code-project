import sys, numpy as np, pandas as pd; SP = sys.argv[1]; FEE = .0008; d = pd.read_parquet("/home/user/quant/data/stock_SOXX_5m.parquet"); d.index = d.index.tz_convert("America/New_York"); d = d.rename(columns=dict(open="o", high="h", low="l", close="c"))[list("ohlc")]; hm = d.index.hour * 60 + d.index.minute; d = d[(hm >= 570) & (hm < 960)]; D = d.c.groupby(d.index.date).last(); p4 = D.rolling(4).mean().shift(); day = d.index.date; M = pd.Series(day).map(p4).values.astype(float); O, H, L, C = (d[k].values for k in "ohlc"); n = len(C); days = {q: i for i, q in enumerate(D.index)}; dn = np.array([days[q] for q in day]); c0 = np.searchsorted(day, pd.Timestamp("2025-12-22").date())
def g(r): r = np.asarray(r); w, l = r[r > 0], r[r <= 0]; return f"{len(r):4d}번 {len(w)/max(len(r),1):.0%} {w.mean()/-l.mean():.2f}:1 {r.mean()*100:+.2f}%" if len(w) > 2 and len(l) > 2 else f"{len(r)}번 {r.mean()*100 if len(r) else 0:+.2f}%"
rng = np.random.default_rng(2); print("장중 5분봉", D.index[0], D.index[-1], "선 = 앞 4일 종가 평균(장중 5일선)")
def run(sel, sd, sm, dist=None, mx=5):
    out = []; busy = -1
    for i in sel:
        if i <= busy or i >= n - 2: continue
        P = O[i+1]; Dd = abs(M[i] / P - 1) if dist is None else dist; st = P * (1 - sd * Dd * sm); r = None; b = i + 1
        while b < n and dn[b] <= dn[i] + mx:
            t = M[b] if dist is None else P * (1 + sd * Dd)
            if (L[b] <= st if sd > 0 else H[b] >= st): r = sd * ((min(O[b], st) if sd > 0 else max(O[b], st)) / P - 1) if b > i + 1 else -Dd * sm; break
            if (H[b] >= t if sd > 0 else L[b] <= t): r = sd * ((max(O[b], t) if sd > 0 else min(O[b], t)) / P - 1); break
            b += 1
        if r is None: b = min(b, n) - 1; r = sd * (C[b] / P - 1)
        out.append((i, r - FEE)); busy = b
    return out
dv = C / M - 1
for sd in (1, -1):
    for x in (.02, .03, .04, .05, .06):
        s = sd * dv <= -x; sel = np.flatnonzero(s & ~np.r_[False, s[:-1]] & np.isfinite(M))
        for sm in (.5, 1, 2):
            t = run(sel, sd, sm); i = np.array([q[0] for q in t]); r = np.array([q[1] for q in t]); a, b = r[i < c0], r[i >= c0]; rr = [q[1] for q in run(np.sort(rng.integers(400, n - 500, 700)), sd, sm, x)]
            print("롱" if sd > 0 else "숏", f"{x:.0%} 손절 {sm}배", g(r), "| 앞해", g(a), "| 뒷해", g(b), f"| 아무 때 {np.mean(rr)*100:+.2f}", "★" if len(a) > 5 and len(b) > 5 and a.mean() > 0 and b.mean() > 0 and r.mean() > np.mean(rr) else "")
