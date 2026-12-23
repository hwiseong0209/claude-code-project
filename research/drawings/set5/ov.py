"""FVG만 / 지지대만 / 겹침: 처음 닿은 가격에서 +X%가 -X%보다 먼저 오는 확률과 20일 뒤. 같은 시기 아무 날과 비교. 미래 정보 안 씀(지지대·FVG 모두 지난주까지로 계산)"""
import sys, numpy as np, pandas as pd
SP, part = sys.argv[1], sys.argv[2]; sys.path.insert(0, f"{SP}/sf"); import run as R
KS = ("IXIC", "GSPC", "DJI", "RUT", "SOX"); DT = {k: R.load(SP, k) for k in KS}
def flip(D): return pd.DataFrame({"o": 1e6 / D.o, "h": 1e6 / D.l, "l": 1e6 / D.h, "c": 1e6 / D.c}, index=D.index)
def levels(W, LN, tol, nt, line):
    H, L, C = W.h.values, W.l.values, W.c.values; n = len(W); sw = sorted([(i, H[i]) for i in range(4, n-4) if H[i] == H[i-4:i+5].max()] + [(i, L[i]) for i in range(4, n-4) if L[i] == L[i-4:i+5].min()]); I = np.array([i for i, _ in sw]); Pp = np.array([p for _, p in sw]); out = [[] for _ in range(n)]
    for t in range(60, n):
        m0 = (I >= t - 260) & (I <= t - 5); ps = Pp[m0]; c = C[t-1]; v = []
        for p in ps[(ps > c * .75) & (ps < c * 1.02)]:
            m = ps[np.abs(ps / p - 1) <= tol]
            if len(m) >= nt: v.append(("가로", float(np.median(m))))
        if line and LN is not None and LN[t] is not None: v.append(("선", LN[t][0] * t + LN[t][1]))
        out[t] = sorted(set(v), key=lambda z: -z[1])
    return out
def events(D, W, LV, near=.01, mn=.005, big=None):
    O, H, L, C = (D[k].values for k in "ohlc"); h, l = W.h.values, W.l.values; b = (W.c - W.o).abs().values; ix = D.index; act = []; out = []; last = -99; armed = {}
    for t in range(62, len(W)):
        i = t - 2                                                             # t-1주가 셋째 캔들
        if l[t-1] / h[t-3] - 1 > mn and (big is None or b[t-2] > big * (b[t-3] + b[t-1])): act.append(dict(top=l[t-1], bot=h[t-3], st=l[t-3], t=t))
        act = [z for z in act if t - z["t"] < 52]; a = ix.searchsorted(W.index[t-1], side="right"); e = ix.searchsorted(W.index[t], side="right"); S = LV[t]
        for j in range(a, e):
            hitF = [z for z in act if L[j] <= z["top"] and not z.get("used")]
            for z in hitF: z["used"] = True; z["d"] = j
            hitS = [s for s in S if L[j] <= s[1] < C[j-1] and C[max(0, j-15):j].max() >= s[1] * 1.03]
            act = [z for z in act if L[j] > z["bot"] or z.get("d") == j]
            if j - last < 10 or j < 300: continue
            if hitF:
                z = max(hitF, key=lambda z: z["top"]); o = [s for s in S if z["bot"] * (1 - near) <= s[1] <= z["top"] * (1 + near)]; out.append((j, min(O[j], z["top"]), "겹침" if o else "FVG만", o[0][0] if o else None, z["bot"], z["top"], z["st"], t, o[0][1] if o else np.nan)); last = j
            elif hitS and not any(z["bot"] * (1 - near) <= hitS[0][1] <= z["top"] * (1 + near) for z in act): out.append((j, min(O[j], hitS[0][1]), "지지대만", hitS[0][0], np.nan, np.nan, np.nan, t, hitS[0][1])); last = j
    return out
def outcome(D, j, e, X):
    H, L, C, O = (D[k].values for k in "hlco"); n = len(C)
    if L[j] <= e * (1 - X): return 0.0
    for q in range(j + 1, min(n, j + 130)):
        if L[q] <= e * (1 - X): return 0.0
        if H[q] >= e * (1 + X): return 1.0
    return np.nan
def table(kw, big=None, mirror=False, near=.01):
    rows = []
    for k in KS:
        D, W, LN = DT[k]
        if mirror: D = flip(D); W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna(); LN = None
        C = D.c.values; rng = np.random.default_rng(2); n = len(C)
        for j, e, kind, sk, bot, top, st, t, sv in events(D, W, levels(W, LN, **kw), near=near, big=big):
            if D.index[j] < pd.Timestamp("1990") or j + 25 > n: continue
            r = dict(k=k, d=D.index[j], kind=kind, sk=sk, r20=C[j+20] / e - 1, bot=bot, top=top, st=st, t=t, e=e, sv=sv); lo, hi = max(300, j - 500), min(n - 26, j + 500); q = rng.integers(lo, hi, 30)
            for X in (.03, .05): r[f"w{X}"] = outcome(D, j, e, X); r[f"b{X}"] = np.nanmean([outcome(D, m, C[m], X) if D.l.values[m] > C[m] * (1 - X) else np.nan for m in q])
            r["b20"] = np.mean([C[m+20] / C[m] - 1 for m in q]); rows.append(r)
    return pd.DataFrame(rows)
def show(nm, x):
    x = x[x.d >= "2000"]
    for kind in ("FVG만", "지지대만", "겹침"):
        z = x[x.kind == kind].sort_values("d")
        if len(z) < 5: print(f"{nm} {kind}: {len(z)}번"); continue
        g = (z.d.diff().dt.days > 14).cumsum().values; c = (z["w0.05"] - z["b0.05"]).groupby(g).mean(); print(f"{nm} {kind}: {len(z)}번 | 3% {z['w0.03'].mean():.0%} (아무날 {z['b0.03'].mean():.0%}) | 5% {z['w0.05'].mean():.0%} (아무날 {z['b0.05'].mean():.0%}) | 20일 {z.r20.mean()*100:+.1f} ({z.b20.mean()*100:+.1f}) | 묶어서 {len(c)}번 차 {c.mean()*100:+.0f}%p t {c.mean()/c.std()*len(c)**.5:.1f}")
if __name__ == "__main__":
    B0 = dict(tol=.015, nt=3, line=True)
    if part == "a": x = table(B0); pd.to_pickle(x, f"{SP}/sf/ov.pkl"); show("기본", x); show(" 2013~", x[x.d >= "2013"]); show(" 2000~12", x[x.d < "2013"]); show(" 나스닥", x[x.k == "IXIC"])
    if part == "b": show("가로만", table(dict(tol=.015, nt=3, line=False))); show("선만", table(dict(tol=.0001, nt=99, line=True)))
    if part == "c": show("가로 2번", table(dict(tol=.015, nt=2, line=False))); show("가로 4번 2%", table(dict(tol=.02, nt=4, line=False)))
    if part == "d": show("큰 가운데 캔들", table(B0, big=1)); show("딱 붙은 것만(0%)", table(B0, near=0))
    if part == "e": show("숏(저항+약세FVG)", table(dict(tol=.015, nt=3, line=False), mirror=True)); show("숏, 가로 2번", table(dict(tol=.015, nt=2, line=False), mirror=True))
