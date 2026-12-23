"""주봉 5년(260개) 구간. 선은 지금 가격 바로 위 1개, 바로 아래 1개만. 화면 안 자료로만 긋고, 화면 밖 5년 고점은 확인용"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; s = open(f"{SP}/set1/gen.py").read().replace("f\"{'①②③④⑤'[i]} {NAME[t[2]]} {t[1]:,.0f}\", fontsize=11.5", "f\"{NAME[t[2]]} {t[1]:,.0f}\", fontsize=12.5").replace("n + 48", "n + 70")
g = {"__name__": "x"}; exec(s, g); draw = g["draw"]; D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["1995-01-01":]; W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna(); N = 260
def cands(x):
    H, L, C = x.h.values, x.l.values, x.c.values; n = len(x); c = C[-1]; at = lambda r, i: r[0] + r[1] * (i - r[2]); ln = lambda v, a, b: (v[a], (v[b] - v[a]) / (b - a), a, b); out = []
    lows = [i for i in range(4, n - 4) if L[i] == L[i-4:i+5].min()]; highs = [i for i in range(4, n - 4) if H[i] == H[i-4:i+5].max()]
    big = [i for i in range(8, n - 8) if L[i] == L[i-8:i+9].min() and L[i] <= H[max(0, i-52):i+1].max() * .9]
    for a in big:
        brk = None; prev = None
        for t in range(a + 16, n + 1):                      # t주 시작 시점, 종가 t-1까지
            if prev is not None and C[t-1] < at(prev, t-1) * .98: brk = (prev, t - 1)
            if L[a+1:t].min() < L[a]: prev = None; break
            ps = [p for p in lows if p - a >= 10 and p + 4 <= t - 1 and L[p] > L[a] and L[p+1:t].min() >= L[p]]
            if not ps: prev = None; continue
            p = min(ps, key=lambda p: (L[p] - L[a]) / (p - a)); r = ln(L, a, p); k = np.arange(p + 1, t); prev = None if len(k) and (C[k] < at(r, k) * .98).any() else r
        if prev is not None: out.append(("지지", prev))
        if brk and n - brk[1] <= 52 and not (C[brk[1]:] > at(brk[0], np.arange(brk[1], n)) * 1.02).any(): out.append(("깨진", brk[0]))
    a = int(np.argmax(H)); ps = [p for p in highs if p > a + 6 and L[a:p+1].min() <= H[a] * .9 and H[p] >= L[a:p+1].min() * 1.05 and H[p+1:].max() <= H[p] * 1.02]
    if ps:
        p = max(ps, key=lambda p: (H[p] - H[a]) / (p - a)); r = ln(H, a, p); k = np.arange(p + 1, n)
        if not (C[k] > at(r, k) * 1.02).any(): out.append(("하락", r))
    for q in highs:
        if C[q+1:].max() > H[q] * 1.01: continue
        tp = [q]
        for z in highs:
            if z > tp[-1] and abs(H[z] / H[q] - 1) <= .015 and L[tp[-1]:z].min() <= H[q] * .95: tp.append(z)
        m = max(H[i] for i in tp); out.append(("가로", (m, 0.0, q, q), tp))
    return out, at
def two(x):
    cs, at = cands(x); n = len(x); c = x.c.iloc[-1]; v = lambda z: at(z[1], n - 1) / c - 1
    up = sorted([z for z in cs if z[0] != "지지" and -.01 <= v(z) <= .12], key=lambda z: (round(v(z) / .015), -len(z[2]) if len(z) > 2 else 0)); dn = sorted([z for z in cs if z[0] == "지지" and -.15 <= v(z) <= .01], key=lambda z: -v(z))
    return up[:1] + dn[:1], v
if __name__ == "__main__":
    rng = np.random.default_rng(); ends = [pd.Timestamp(t) for t in ("2018-01-26", "2011-07-29", "2019-09-06", "2012-11-23", "2004-05-07", "2008-01-18", "2014-12-12", "2023-02-03", "2006-02-24", "2016-07-29")]
    got, yrs, tr = [], set(), 0
    while len(got) < 9 and tr < 700:
        tr += 1; e = int(rng.integers(N + 5, len(W) - 14)); d = W.index[e-1]
        if d < pd.Timestamp("2001-06-01") or d.year in yrs or any(abs((d - t).days) < 120 for t in ends) or d > pd.Timestamp("2025-11-01"): continue
        w = W.iloc[e-N:e]; s_ = 1000 / w.c.iloc[0] * rng.uniform(.6, 1.8); x = (w * s_).reset_index(drop=True); ls, v = two(x)
        if len(ls) < 2 or min(abs(v(z)) for z in ls) > .03: continue
        yrs.add(d.year); got.append(dict(e=e, s=s_, x=x, ls=ls))
    pd.to_pickle(got, f"{SP}/set2/pool.pkl"); print("뽑음", len(got), "시도", tr)
    for i, q in enumerate(got): print(i, round(q["x"].c.iloc[-1]), draw(q["x"], q["ls"], str(i), f"{SP}/set2/p{i}.png", 60))
    from PIL import Image
    ims = [Image.open(f"{SP}/set2/p{i}.png") for i in range(len(got))]; w, h = ims[0].size; M = Image.new("RGB", (w * 3, h * 3), "white")
    for i, im in enumerate(ims): M.paste(im, ((i % 3) * w, (i // 3) * h))
    M.save(f"{SP}/set2/pool.png")
