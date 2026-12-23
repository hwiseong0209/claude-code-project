"""캔들 따로인 자리에서 어디서 사나: A = FVG에 처음 닿을 때, B = 오더블럭까지 왔을 때. 손절(오더블럭·첫 캔들 중 깊은 쪽)과 익절(FVG 두 배)은 같음. 속슬 3배, 수수료 뺌"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri8 as T, stp as S, part as Pt
def job(a):
    iv, D, D5 = a; x = T.run(D, iv, "SOXX", hi=1.); O, H, L, C = (D[k].values for k in "ohlc"); n = len(C); I = D.index; lim, wait = Pt.LIM[iv], T.LIM["60m" if iv == "60mx" else iv][1]; up = C > pd.Series(C).rolling(200).mean().values; rng = np.random.default_rng(5); out = []; T5 = D5.index
    for r in x.itertuples():
        i, sd, k = int(r.i), int(r.sd), int(r.k); lo, hi = min(r.top, r.bot), max(r.top, r.bot)
        if max(0, min(H[i], hi) - max(L[i], lo)) / (hi - lo) < .95 or I[i-1].date() != I[i+1].date(): continue
        tp = (lo if sd > 0 else hi) + sd * 2 * (hi - lo); st = min(r.zb, L[i-1]) if sd > 0 else max(r.zb, H[i-1])
        for nm, e in (("A", hi if sd > 0 else lo), ("B", r.et)):
            j = next((z for z in range(i + 2, min(n - 5, i + 2 + wait)) if sd * ((L[z] if sd > 0 else H[z]) - e) <= 0), None)
            if j is None or sd * (O[j] - st) <= 0: continue
            px = min(O[j], e) if sd > 0 else max(O[j], e); a_, b_ = I[max(0, k-20)], I[j]; g = pd.date_range(a_.floor("5min"), b_, freq="5min"); m = g.hour * 60 + g.minute; have = T5[(T5 >= a_) & (T5 <= b_)]; need = ((m >= 240) & (m < 1200) & np.isin(g.date, np.unique(have.date))).sum(); go = lambda o_, h_, l_, c_, q: S.go("a", 0, o_, h_, l_, c_, q, px, st, tp, 0, 0, sd, lim)
            w = np.arange(max(210, j - 1500), min(n - lim - 2, j + 1500)); w = w[up[w] == (r.trend == (sd > 0))]; w = rng.choice(w, min(40, len(w)), replace=False) if len(w) else w
            out.append(dict(nm=nm, iv=iv, sd=sd, sig=I[i], d=I[j], trend=r.trend, cnt=r.cnt, three=r.three, full=len(have) / max(1, need), rr=abs(tp - px) / abs(px - st), R=go(O, H, L, C, j) * 300 + .4, rR=np.mean([go(*(q[e2+1:e2+1+lim] * px / C[e2] for q in (O, H, L, C)), 0) for e2 in w]) * 300 + .4 if len(w) else np.nan))
    return pd.DataFrame(out)
if __name__ == "__main__":
    from multiprocessing import Pool
    X = pd.read_pickle(f"{SP}/day/extX_SOXX.pkl")
    with Pool(4) as p: y = pd.concat(p.map(job, [(iv, D, X["5m"]) for iv, D in X.items()], chunksize=1)).reset_index(drop=True)
    y.to_pickle(f"{SP}/day/fvgin.pkl")
    def dd(b):
        K = []
        for r in b.sort_values("d").itertuples():
            if not any(z.sd == r.sd and abs(z.sig - r.sig) <= pd.Timedelta("40min") and abs(z.d - r.d) <= pd.Timedelta("60min") for z in K): K.append(r)
        return b.loc[[r.Index for r in K]]
    for nm, t in (("A", "FVG 닿을 때"), ("B", "오더블럭 닿을 때")):
        for l, f in (("전부", lambda b: b), ("추세", lambda b: b[b.trend]), ("추세+이어진 캔들", lambda b: b[b.trend & (b.full >= .95)]), ("추세+같은색3", lambda b: b[b.trend & b.three]), ("추세+지지3", lambda b: b[b.trend & (b.cnt >= 3)])):
            b = dd(f(y[y.nm == nm])); print(t, l, f"{len(b)}번 승 {(b.R>0).mean():.0%} 평균 {b.R.mean():+.2f} (아무때 {b.rR.mean():+.2f}) 이길때 {b.R[b.R>0].mean():+.1f} 질때 {b.R[b.R<=0].mean():+.1f} 큰3 뺀 평균 {b.R.sort_values()[:-3].mean():+.2f}")
