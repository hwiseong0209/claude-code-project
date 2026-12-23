"""JJ 사이먼(공정가)·케인(4시간봉 털기+SMT+iFVG) 1분봉. 숫자는 알려진 그대로. 다음 봉 시가 진입, 같은 봉에 둘 다 닿으면 손절"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; NQ = 41.
def load(t): d = pd.read_parquet(f"{SP}/pro/{t}_1m.parquet"); d.index = d.index.tz_convert("America/New_York"); return d
Q, S = load("QQQ"), load("SPY"); S = S.reindex(Q.index); O, H, L, C = (Q[k].values.astype(float) for k in "ohlc"); SH, SL = S.h.values, S.l.values; I = Q.index; hm = I.hour * 60 + I.minute; day = np.array([x.toordinal() for x in I.date]); at = pd.Series(np.maximum(H - L, np.maximum(abs(H - np.r_[C[0], C[:-1]]), abs(L - np.r_[C[0], C[:-1]])))).ewm(alpha=1/14, adjust=False).mean().values; days = np.unique(day); st = {d: (np.searchsorted(day, d), np.searchsorted(day, d, "right")) for d in days}
def play(j, e, sd, sl, tp, end, be=None):
    """be: 1배 가면 손절을 본전으로"""
    s = sl; r = abs(e - sl)
    for w in range(j, end + 1):
        a, b = (L[w], H[w]) if sd > 0 else (-H[w], -L[w]); E, S_, T = sd * e, sd * s, sd * tp
        if a <= S_: return sd * ((min(sd * O[w], S_) * sd if w > j else s) / e - 1), w
        if b >= T: return sd * (tp / e - 1), w
        if be and b >= E + be * r: s = e
    return sd * (C[end] / e - 1), end
def swing(w, up, lo):
    """w 전에 확정된 마지막 스윙(양옆 2봉)"""
    for k in range(w - 3, lo + 1, -1):
        if up and H[k] == H[k-2:k+3].max(): return H[k]
        if not up and L[k] == L[k-2:k+3].min(): return L[k]
def jj(t0, t1, cont=15, mode="둘다"):
    out = []
    for d in days:
        a, b = st[d]; z = np.flatnonzero((hm[a:b] >= t0) & (hm[a:b] < t1)) + a
        if len(z) < 60: continue
        fv = C[z[0] - 1] if day[z[0] - 1] == d else O[z[0]]; busy = -1; end = z[-1]
        for w in z[2:-2]:
            if w <= busy: continue
            m = hm[w] - t0; body = C[w] - O[w]; sd = 1 if body > 0 else -1
            if abs(body) < 1.5 * at[w-1]: continue
            lv = swing(w, sd > 0, a)
            if lv is None or not (sd * C[w] > sd * lv and sd * C[w-1] <= sd * lv): continue
            A = at[w] * NQ; R = (16.5 if A < 7 else 25 if A <= 20 else 50) / NQ; e = O[w+1]; away = sd * (e - fv) > 0
            if m < cont: ok, k = away, "멀어짐"
            else: ok, k = sd * (fv - e) >= 1.5 * R, "돌아옴"
            if not ok: continue
            r, x = play(w + 1, e, sd, e - sd * R, e + sd * 1.5 * R, end); out.append((I[w+1], k, sd, r, R / e, w + 1, end)); busy = x
    return pd.DataFrame(out, columns=["d", "k", "sd", "r", "risk", "j", "E"])
def kane(ref=(360, 600), win=(600, 780), smt=True, be=1., tgt="반대쪽", iv=1):
    out = []
    for d in days:
        a, b = st[d]; q = hm[a:b]; r0 = np.flatnonzero((q >= ref[0]) & (q < ref[1])) + a; z = np.flatnonzero((q >= win[0]) & (q < win[1])) + a
        if len(r0) < 60 or len(z) < 60: continue
        end = np.flatnonzero(q < 958)[-1] + a; hi, lo = H[r0].max(), L[r0].min(); shi, slo = np.nanmax(SH[r0]), np.nanmin(SL[r0])
        for sd in (1, -1):
            l, h, o, c = (L, H, O, C) if sd > 0 else (-H, -L, -O, -C); sl_ = SL if sd > 0 else -SH; ref_l, sref = (lo, slo) if sd > 0 else (-hi, -shi); x = None
            for w in z:
                if l[w] < ref_l and (x is None or l[w] < l[x]): x = w
                if x is None or w <= x: continue
                if w - x > 45: break
                if smt and np.nanmin(sl_[z[0]:w+1]) < sref: break       # 짝도 털렸으면 SMT 아님
                g = [k for k in range(max(z[0], x - 20), x + 1) if k + 1 < w and l[k-1] > h[k+1]]   # 내려올 때 생긴 하락 FVG
                if not g: continue
                k = g[-1]; top = l[k-1]
                if c[w] > top and c[w-1] <= top and w + 1 <= end:
                    e = O[w+1]; s = sd * l[x]; R = sd * (e - s)
                    if R <= 0: break
                    T = (hi if sd > 0 else lo) if tgt == "반대쪽" else e + sd * 2 * R
                    if sd * (T - e) < R: break
                    r, xx = play(w + 1, e, sd, s, T, end, be); out.append((I[w+1], "케인", sd, r, R / e, w + 1, end)); break
    return pd.DataFrame(out, columns=["d", "k", "sd", "r", "risk", "j", "E"])
def g(a, cost=.0001, lev=1):
    if len(a) < 8: return f"{len(a)}번"
    r = (a.r * lev - cost) * 100; w, l = r[r > 0], r[r <= 0]; dd = r.groupby(a.d.dt.date).mean(); return f"{len(r)}번 {len(w)/len(r):.0%} {w.mean()/-l.mean():.2f}:1 {r.mean():+.3f}% t{dd.mean()/(dd.std()/np.sqrt(len(dd))):+.1f}"
def rnd(a, tpm=1.5):
    """같은 시각, 다른 날, 같은 손절폭·1.5배"""
    rng = np.random.default_rng(5); v = []
    for q in a.sample(min(len(a), 300), random_state=1).itertuples():
        for d in rng.choice(days, 6):
            s0, s1 = st[d]; z = np.flatnonzero(hm[s0:s1] == hm[q.j]) + s0; f = np.flatnonzero(hm[s0:s1] <= hm[q.E]) + s0
            if len(z): e = O[z[0]]; R = q.risk * e; v.append(play(z[0], e, q.sd, e - q.sd * R, e + q.sd * tpm * R, f[-1])[0])
    v = np.array(v); return f"아무 날 {(v>0).mean():.0%} {(v.mean()-.0001)*100:+.3f}%"
def show(n, a):
    c = pd.Timestamp("2025-12-22", tz=I.tz); print(f"{n}: 합 {g(a)} | 앞해 {g(a[a.d < c])} | 뒷해 {g(a[a.d >= c])} | {rnd(a) if len(a) > 20 else ''} | 바이낸스 0.08% {g(a, .0008)} | 손절폭 {a.risk.median()*100:.2f}%" if len(a) else f"{n}: 0번")
if __name__ == "__main__":
    a = jj(570, 660); show("JJ 9:30~11시", a); show("   멀어짐(첫 15분)", a[a.k == "멀어짐"]); show("   돌아옴", a[a.k == "돌아옴"]); show("JJ 14~15시", jj(840, 900))
    for n, k in (("케인 정석(10~13시)", {}), ("케인 SMT 없이", dict(smt=False)), ("케인 본전 이동 없이", dict(be=None)), ("케인 목표 2배", dict(tgt="2")), ("케인 10~14시봉 털기(14~15:30)", dict(ref=(600, 840), win=(840, 930)))): show(n, kane(**k))
