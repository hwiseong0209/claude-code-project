import sys, os, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import pipe as P
def trades(t, late=False, sweep=True):
    X, _ = P.frames(t, "A", {}) if False else P.frames(t, "A", BARS); D = X[(t, "5m")]; I = D.index; hm = I.hour * 60 + I.minute; day = np.array([d.toordinal() for d in I.date]); O, H, L, C = (D[k].values.astype(float) for k in "ohlc"); atr = pd.Series(H - L).rolling(20).mean().values; reg = (hm >= 570) & (hm < 960); out = []; B = {}
    for d in np.unique(day):
        z = np.flatnonzero((day == d) & reg)
        if len(z) >= 40: B[d] = z
    ds = sorted(B); end = 870 if late else 660
    for n, d in enumerate(ds[1:], 1):
        z = B[d]; pz = B[ds[n-1]]; pm = np.flatnonzero((day == d) & (hm < 570)); a0 = z[0]; E = z[-1]
        for sd in (1, -1):
            o, c = sd * O, sd * C; h, l = (H, L) if sd > 0 else (-L, -H); pdl, pdh = l[pz].min(), h[pz].max(); pml, pmh = (l[pm].min(), h[pm].max()) if len(pm) >= 5 else (np.inf, -np.inf); lv = ([pml] if np.isfinite(pml) else []) + ([pdl] if not np.isfinite(pml) or pml >= pdl else [])
            t0 = next((q for q in z if hm[q] < end and any(l[q] < v for v in lv)), None) if sweep else a0
            if t0 is None: continue
            got = None; hiT = min(E, t0 + 12) if sweep else next((q for q in z[::-1] if hm[q] < end), E); x = t0
            for q in range(t0, hiT + 1):
                if l[q] < l[x]: x = q
                if q <= x: continue
                f = next((w for w in range(x - 1, max(3, x - 60), -1) if w + 2 <= q and h[w] == h[w-2:w+3].max() and day[w] == d), None)
                if f is None or c[q] <= h[f]: continue
                g = [(l[i+1] - h[i-1], i) for i in range(x + 1, q + 1) if i + 1 <= E and l[i+1] - h[i-1] >= .25 * atr[i-1] and c[i] - o[i] >= atr[i-1]]
                if g: got = (max(g)[1], max(q, max(g)[1] + 1), f); break
            if got is None: continue
            i, s, f = got; e = l[i+1]; st = l[x]; j = next((w for w in range(s + 1, min(E, s + 12) + 1) if l[w] <= e), None)
            if j is None or (not late and hm[j] >= 720) or o[j] <= st: continue
            px = min(o[j], e); top = max(h[z[0]:s+1].max(), pmh); tg = sorted(v for v in (top, pdh) if v > px); tp = tg[0] if tg else None; r = px - st
            out.append(dict(tk=t, sd=sd, t0=t0, x=x, f=f, i=i, s=s, j=j, E=E, d=I[j], px=sd * px, st=sd * st, tp=sd * tp if tp is not None else np.nan, tp2=sd * (px + 2 * r), rr=(tp - px) / r if tp is not None else np.nan, risk=r / abs(px)))
    y = pd.DataFrame(out); rng = np.random.default_rng(3); bod = {d: B[d] for d in ds}
    def go(j, E, sd, px, st, tp, k=1.):
        for w in range(j, E + 1):
            a, b = (L[w] * k, H[w] * k) if sd > 0 else (-H[w] * k, -L[w] * k)
            if a <= sd * st: return (min(sd * O[w] * k, sd * st) - sd * px) / px if w > j else sd * (st - px) / px
            if w > j and b >= sd * tp: return sd * (tp - px) / px
        return sd * (C[E] * k - px) / px
    for nm, tp in (("r", "tp"), ("r2", "tp2")):
        v, b = [], []
        for q in y.itertuples():
            T = getattr(q, tp)
            if not np.isfinite(T): v.append(np.nan); b.append(np.nan); continue
            v.append(go(q.j, q.E, q.sd, q.px, q.st, T)); w = []; off = q.j - B[day[q.j]][0]
            for d in rng.choice(ds, 60):
                z = B[d]
                if off < len(z) - 1 and d != day[q.j]: w.append(go(z[off], z[-1], q.sd, q.px, q.st, T, q.px / O[z[off]]))
            b.append(np.mean(w))
        y[nm] = v; y["b" + nm] = b
    return y
BARS = pd.read_pickle(f"{SP}/day/bars4.pkl") if os.path.exists(f"{SP}/day/bars4.pkl") else {}
def job(a): return trades(a[0], a[1], a[2]).assign(kind=a[3])
def f(b, c="r", mn=1.):
    if c == "r": b = b[b.rr >= mn]
    b = b[b[c].notna()]; k = np.where(b.tk.isin(["SOXX", "QQQ", "SPY"]), 3, 1); R = (b[c] * k - .002) * 100; B_ = (b["b" + c] * k - .002) * 100; e = R - B_
    return f"{len(b):4d}번 승 {(R>0).mean():.0%} 평균 {R.mean():+.2f} (아무 날 {B_.mean():+.2f}, 차이 t {e.mean()/(e.std()/np.sqrt(len(b))):.1f}) 이길때 {R[R>0].mean():+.2f} 질때 {R[R<=0].mean():+.2f} 손절폭단위 {(b[c]/b.risk).mean():+.2f} ({(b['b'+c]/b.risk).mean():+.2f}) 큰5 뺀 {R.sort_values()[:-5].mean():+.2f}" if len(b) > 6 else f"{len(b)}번 {R.round(2).tolist()}"
if __name__ == "__main__":
    from multiprocessing import Pool
    TK = sys.argv[2].split(","); J = [(t, *k) for t in TK for k in ((False, True, "정석"), (True, True, "시간 제한 없음"), (False, False, "털기 없이"))]
    with Pool(4) as p: y = pd.concat(p.map(job, J, chunksize=1)).reset_index(drop=True)
    y.to_pickle(f"{SP}/day/ict_{sys.argv[3]}.pkl"); m = y[y.kind == "정석"]; print("★정석(반대쪽 유동성 익절)", f(m)); print("  속스만", f(m[m.tk == "SOXX"])); print("  롱", f(m[m.sd > 0])); print("  숏", f(m[m.sd < 0])); print("  앞 1년", f(m[m.d < "2025-12-22"])); print("  최근 1년", f(m[m.d >= "2025-12-22"])); print("  익절 2배 고정", f(m, "r2")); print("  속스, 2배 고정", f(m[m.tk == "SOXX"], "r2"))
    for k in ("시간 제한 없음", "털기 없이"): print(k, f(y[y.kind == k])); print("  2배 고정", f(y[y.kind == k], "r2"))
