import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/ma5/day.py").read().split('if __name__')[0].replace("86400*365*7", "86400*365*16")); sx, ss, X = get("SOXX"), get("SOXS"), get("^IXIC"); c = X.c; m2, m6 = c.rolling(200).mean(), c.rolling(60).mean()
full = sx.join(ss, rsuffix="S", how="inner"); J = full[full.index <= "2026-12-21"]; O, H, L, C, oS, hS, lS, cS = (J[k].values.astype(float) for k in ("o", "h", "l", "c", "oS", "hS", "lS", "cS")); I = J.index; r1, r3 = pd.Series(C, I).pct_change(), pd.Series(cS, I).pct_change(); w = (r3 + 3 * r1).abs() > .03; print("-3배와 3%p 넘게 다른 날(5년)", int((w & (I >= "2021-12-22")).sum()))
m5 = pd.Series(C).rolling(5).mean().values; p4 = pd.Series(C).rolling(4).mean().values; dv = C / m5 - 1; dn = ((c < m2) & (c < m6)).reindex(I, method="ffill").values
def px(b, t): return np.clip(cS[b-1] * (1 - 3 * (t / C[b-1] - 1)), lS[b], hS[b])
def run(x, sm, start, m=None):
    out = []; busy = -1
    for i in np.flatnonzero((dv >= x) & (I >= start)):
        if i <= busy or i >= len(C) - 1 or (m is not None and not m[i]): continue
        P, Q = C[i], cS[i]; D = abs(m5[i] / P - 1); S = P * (1 + D * sm); r = None
        for k in range(1, 6):
            b = i + k
            if b >= len(C): break
            if O[b] >= S: r = oS[b]; break
            if H[b] >= S: r = px(b, S); break
            if O[b] <= p4[b-1]: r = oS[b]; break
            if L[b] <= p4[b-1]: r = px(b, p4[b-1]); break
        if r is None: b = min(b, len(C) - 1); r = cS[b]
        out.append((I[i], I[b], Q, r, r / Q - 1 - .0008, b - i)); busy = b
    return pd.DataFrame(out, columns=["d", "e", "산", "판", "g", "n"])
def eq(r, w): e = (1 + w * r).cumprod(); return f"{e.iloc[-1]-1:+.0%}/{(e/e.cummax().clip(lower=1)-1).min():.0%}"
for lab, st in (("5년", "2021-12-22"), ("2011~", "2011-01-01")):
    for x, sm in ((.04, 1), (.05, 1), (.05, 2), (.06, 1)):
        a = run(x, sm, st); r = a.g; print(lab, f"속스 +{x:.0%} 손절{sm}배 SOXS", g(r), f"이길때 {r[r>0].mean():+.1%} 질때 {r[r<=0].mean():+.1%} 최악 {r.min():.0%}", {f"{w:.0%}": eq(r, w) for w in (.33, 1.)}, "| 나스닥 두 선 아래일 때", g(run(x, sm, st, dn).g))
        if x == .05 and sm == 1: print("     해별", {y: (len(z), f"{z.mean():+.1%}") for y, z in r.groupby(a.d.dt.year)}, "뺀 5년 이전" if lab != "5년" else "", g(r[a.d < "2021-12-22"]) if lab != "5년" else "")
a = run(.05, 1, "2021-12-22"); a["g"] *= 100; print(a.tail(6).assign(d=lambda z: z.d.dt.strftime("%m-%d"), e=lambda z: z.e.dt.strftime("%m-%d")).round(2).to_string(index=False))
bl = c < m2; hd = bl & (bl.shift().rolling(10).sum() == 10) & (X.h >= m2 * .99); ev = []; last = -99
for d in X.index[hd & (X.index >= I[0]) & (X.index <= "2026-11-15")]:
    i = X.index.get_loc(d)
    if i - last <= 20: continue
    last = i; j = I.get_loc(d); ev.append((d.strftime("%y-%m"), *(cS[j+k] / cS[j] - 1 for k in (3, 5, 10, 20))))
E = pd.DataFrame(ev, columns=["d", 3, 5, 10, 20]); print("나스닥 200일선 막힌 날 SOXS 사서 들고 있기", len(E), "번", {k: f"{E[k].mean():+.1%} 승 {(E[k]>0).mean():.0%}" for k in (3, 5, 10, 20)}, "| 아무 날", {k: f"{(cS[k:]/cS[:-k]-1).mean():+.1%} 승 {((cS[k:]/cS[:-k]-1)>0).mean():.0%}" for k in (3, 5, 10, 20)}); print(E.round(2).values.tolist())
a4 = C[-4:].mean(); up = 1.05 * .8 * a4 / (1 - 1.05 * .2); f = full.iloc[-1]; print("지금 속스", round(f.c, 2), "SOXS", round(f.cS, 2), "어제", cS[-1].round(2), "| 오늘 SOXS 신호 속스 종가", round(up, 2), "SOXS 약", round(cS[-1] * (1 - 3 * (up / C[-1] - 1)), 2))
