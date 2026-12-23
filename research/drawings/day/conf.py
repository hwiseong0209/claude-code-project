import sys, numpy as np, pandas as pd; from multiprocessing import Pool; SP, name = sys.argv[1], sys.argv[2]; sys.argv = ["x", SP]; sys.path.insert(0, f"{SP}/day"); import ict as T; P = T.P
def bars(t): D = P.frames(t, "A", T.BARS)[0][(t, "5m")]; return D
def levels(D):
    hm = D.index.hour * 60 + D.index.minute; dd = pd.Series(D.index.date, D.index); reg = (hm >= 570) & (hm < 960); a = D[reg].groupby(dd[reg]).agg(h=("h", "max"), l=("l", "min"), c=("c", "last")); pm = D[hm < 570].groupby(dd[hm < 570]).agg(h=("h", "max"), l=("l", "min")); return a, pm
def job(a):
    t, y = a; D = bars(t); ref = "SPY" if t == "QQQ" else "QQQ"; Q = bars(ref); A, pm = levels(D); QA, qp = levels(Q); O, H, L, C, V = (D[k].values.astype(float) for k in "ohlcv"); I = D.index; at = pd.Series(H - L).rolling(20).mean().values; va = pd.Series(V).rolling(20).mean().shift().values; ma20, ma50 = A.c.rolling(20).mean(), A.c.rolling(50).mean(); days = list(A.index); pos = {d: k for k, d in enumerate(days)}; qd = list(QA.index); qpos = {d: k for k, d in enumerate(qd)}
    h1 = D.resample("60min").agg(dict(o="first", h="max", l="min", c="last")).dropna(); hh, hl, hc, hi = h1.h.values, h1.l.values, h1.c.values, h1.index; out = []
    for r in y.itertuples():
        d = I[r.x].date(); k = pos.get(d, 0); m = dict(); sd = r.sd; e = sd * r.px; lo = sd * r.st
        if k < 51: out.append(None); continue
        p = days[k-1]; pc = A.c[p]; m["일봉 방향(20일선)"] = sd * (pc - ma20[p]) > 0; m["일봉 방향(20·50일선)"] = m["일봉 방향(20일선)"] and sd * (ma20[p] - ma50[p]) > 0; x4 = h1[h1.index + pd.Timedelta(hours=1) <= I[r.t0]].c; m["1시간봉 방향"] = len(x4) > 50 and sd * (x4.iloc[-1] - x4.iloc[-50:].mean()) > 0
        hm = I[r.j].hour * 60 + I[r.j].minute; m["장 시작 1시간"] = 570 <= hm < 630; m["10~11시"] = 600 <= hm < 660
        mid = (A.h[p] + A.l[p]) / 2; m["할인 구간"] = sd * (r.px - mid) < 0; seg = slice(r.x, r.s + 1); top = H[seg].max() if sd > 0 else -L[seg].min(); rt = (top - e) / (top - lo); m["되돌림 62~79%"] = .62 <= rt <= .79; m["되돌림 50% 넘게"] = rt >= .5
        q = qpos.get(d); 
        if q:
            z = Q[(Q.index >= pd.Timestamp(d, tz=I.tz) + pd.Timedelta(hours=9, minutes=30)) & (Q.index <= I[r.x])]; pl = QA.iloc[q-1]; b = (z.l.min() < pl.l or (d in qp.index and z.l.min() < qp.l[d])) if sd > 0 else (z.h.max() > pl.h or (d in qp.index and z.h.max() > qp.h[d])); m["SMT(짝은 안 털림)"] = len(z) > 0 and not b
        else: m["SMT(짝은 안 털림)"] = False
        n = hi.searchsorted(I[r.t0].floor("60min")); hit = False
        for g in range(max(2, n - 70), n - 1):
            a, b = (hh[g-1], hl[g+1]) if sd > 0 else (-hl[g-1], -hh[g+1])
            if b <= a: continue
            cl = sd * hc[g+2:n]
            if len(cl) and cl.min() < a: continue
            if lo <= b and lo >= a - (b - a): hit = True; break
        m["1시간봉 FVG 자리"] = hit; m["장대봉 2배"] = sd * (C[r.i] - O[r.i]) >= 2 * at[r.i-1]; m["거래량 2배"] = V[r.i] >= 2 * va[r.i]
        ob = False
        for g in range(r.i - 1, max(r.x - 6, 1), -1):
            if sd * (C[g] - O[g]) < 0:
                lo2, hi2 = sorted((O[g], C[g])); a, b = sorted((O[g+1], C[g+1])); f0, f1 = (H[r.i-1], L[r.i+1]) if sd > 0 else (H[r.i+1], L[r.i-1]); ob = sd * (C[g+1] - O[g+1]) > 0 and a <= lo2 and b >= hi2; m["오더블럭 겹침"] = ob and min(H[g], f1) > max(L[g], f0); break
        m["오더블럭 있음"] = ob; m.setdefault("오더블럭 겹침", False); m["목표 3배 넘게"] = r.rr >= 3; out.append(m)
    F = pd.DataFrame([z or {} for z in out], index=y.index); return y.join(F.add_prefix("F_"))
if __name__ == "__main__":
    y = pd.read_pickle(f"{SP}/day/ict_{name}.pkl"); J = [(t, z) for t, z in y.groupby("tk")]
    with Pool(3) as p: r = pd.concat(p.map(job, J, chunksize=1))
    r.to_pickle(f"{SP}/day/conf_{name}.pkl"); c = [k for k in r.columns if k.startswith("F_")]; print(name, len(r), r.kind.value_counts().to_dict(), {k[2:]: f"{r[k].mean():.0%}" for k in c if r[k].notna().any()})
