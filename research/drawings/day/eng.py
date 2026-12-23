"""오더블럭 = 캔들 2개: 반대색 캔들 k, 바로 다음 캔들 m이 k의 몸통을 전부 덮음(장악형). m은 FVG 첫 캔들이거나 그 앞 2봉 안(eA), 또는 가운데 캔들 자신(eB, 같은 색 3개와는 같이 못 나옴).
구간 = 덮인 캔들 k의 저점~고점, 꼬리 포함. 시가 쪽은 분봉 끊김 때문에 ATR 0.05배까지 봐줌"""
import sys, numpy as np, pandas as pd, time
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import lab2 as Lb
def run(D, iv, tk):
    lim, wait = {"5m": (100, 60), "15m": (60, 40), "60m": (35, 28)}[iv]; O, H, L, C = (D[k].values for k in "ohlc"); n = len(C); hm = D.index.hour + D.index.minute / 60; reg = np.array((hm >= 9.5) & (hm < 16)); up = C > pd.Series(C).rolling(200).mean().values; rng = np.random.default_rng(1); out = []
    for sd in (1, -1):
        o, c = sd * np.log(O), sd * np.log(C); h, l = (np.log(H), np.log(L)) if sd > 0 else (-np.log(L), -np.log(H)); atr = pd.Series(np.r_[h[0] - l[0], np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])]).rolling(20).mean().values
        def en(m, A): k = m - 1; return c[k] < o[k] and c[m] > o[m] and o[m] <= c[k] + .05 * A and c[m] >= o[k]
        for i, top, bot, st, ov, bk, side, three, sz, gap in Lb.find(D, sd):
            if sz < 1.5 or gap < 1: continue
            A = atr[i-1]; lb = sd * np.log(bot); m = next((m for m in (i-1, i-2, i-3) if en(m, A)), None); eA = m is not None and h[m-1] >= lb - .5 * A; eB = en(i, A); k = next((k for k in range(i-2, i-5, -1) if c[k] < o[k]), None); old = k is not None and h[k] >= lb - .25 * A
            if eA: zb, zt = l[m-1], h[m-1]
            elif eB: zb, zt = l[i-1], h[i-1]
            else: zb = zt = np.nan
            j = next((x for x in range(i + 2, min(n - 5, i + 2 + wait)) if sd * ((L[x] if sd > 0 else H[x]) - top) <= 0), None)
            if j is None: continue
            near = H[i:j+1].max() if sd > 0 else L[i:j+1].min(); R = abs(top - st); r = dict(tk=tk, iv=iv, sd=sd, i=i, j=j, m=m if eA else (i if eB else -1), d=D.index[j], sig=D.index[i], top=top, bot=bot, st=st, near=near, zb=np.exp(sd * zb), zt=np.exp(sd * zt), sr=ov or bk, three=three, sz=sz, gap=gap, eA=eA, eB=eB, old=old, reg=reg[j], trend=bool(up[i+1]) == (sd > 0)); q = np.arange(max(210, j - 1500), min(n - lim - 2, j + 1500)); q = q[(up[q] == up[i+1]) & (reg[q] == reg[j])]; q = rng.choice(q, min(8, len(q)), replace=False) if len(q) else q; ok = True
            for nm, lv, tp in (("한번고점", [top], near), ("나눠고점", [top, (top + bot) / 2, bot], near), ("한번2배", [top], top + sd * 2 * R)):
                z = Lb.walk(O, H, L, C, j, lv, st, tp, sd, lim)
                if z is None: ok = False; break
                r[nm] = z[0]; r["e" + nm] = z[1]; v = [Lb.walk(O, H, L, C, a + 1, [None] + [x * C[a] / top for x in lv[1:]], st * C[a] / top, tp * C[a] / top, sd, lim) for a in q]; v = [x[0] for x in v if x]; r["r" + nm] = np.mean(v) if v else np.nan
            if ok and eA:
                pt, pb = np.exp(sd * min(zt, sd * np.log(top))), np.exp(sd * zb)
                for nm, lvl, stp in (("F첫", top, st), ("F오", top, pb), ("O첫", pt, st), ("O오", pt, pb)):
                    if sd * (lvl - stp) <= 0: continue
                    jj = next((y for y in range(i + 2, min(n - 5, i + 2 + wait)) if sd * ((L[y] if sd > 0 else H[y]) - lvl) <= 0), None)
                    if jj is None: continue
                    nr = H[i:jj+1].max() if sd > 0 else L[i:jj+1].min(); z = Lb.walk(O, H, L, C, jj, [lvl], stp, nr, sd, lim)
                    if z: r[nm] = z[0]; v = [Lb.walk(O, H, L, C, a + 1, [None], stp * C[a] / lvl, nr * C[a] / lvl, sd, lim) for a in q]; v = [w[0] for w in v if w]; r["r" + nm] = np.mean(v) if v else np.nan
            if ok: out.append(r)
    return pd.DataFrame(out)
def nolap(y, t):
    o = []
    for g, z in y.sort_values("j").groupby(["tk", "iv", "sd"]):
        last = -1
        for ix, j, e in zip(z.index, z.j, z["e" + t]):
            if j > last: o.append(ix); last = e
    return y.loc[o]
def g(y, T=("한번고점", "나눠고점", "한번2배")):
    s = []
    for t in T:
        q = nolap(y, t)
        if len(q) < 4: s.append(f"{t} {len(q)}번 {[round(v*100,1) for v in q[t]]}"); continue
        v = q[t] * 100; c = (q[t] - q["r" + t]).groupby(q.day).mean(); s.append(f"{t} {len(q)}번/{q.day.nunique()}일 {(v>0).mean():.0%} {v.mean():+.2f} ({q['r'+t].mean()*100:+.2f}) 익{v[v>0].mean():+.1f}손{v[v<=0].mean():+.1f} t{c.mean()/c.std()*len(c)**.5:.1f}")
    return " | ".join(s)
if __name__ == "__main__":
    from multiprocessing import Pool
    t0 = time.time(); X = pd.read_pickle(f"{SP}/day/bars2.pkl"); print(len(X), X[("SOXL", "15m")].index[-1]); J = sorted([(D, iv, t) for (t, iv), D in X.items()], key=lambda a: -len(a[0]))
    with Pool(4) as p: x = pd.concat(p.starmap(run, J, chunksize=1)).reset_index(drop=True)
    x["day"] = [a.date() for a in x.d]; x.to_pickle(f"{SP}/day/eng.pkl"); print(len(x), round(time.time() - t0), "초")
    for iv in ("5m", "15m", "60m"):
        b = x[(x.iv == iv) & x.sr & x.trend & x.three]; q = nolap(b[b.eA], "한번고점"); print("=====", iv, "오더블럭 있음", g(b[b.eA], ("한번고점",)), "| 없음", g(b[~b.eA], ("한번고점",)))
        for nm, lab in (("F첫", "FVG에서 사고 첫 캔들 끝 손절"), ("F오", "FVG에서 사고 오더블럭 끝 손절"), ("O첫", "오더블럭에서 사고 첫 캔들 끝 손절"), ("O오", "오더블럭에서 사고 오더블럭 끝 손절")): w = q[q[nm].notna()]; v = w[nm] * 100; print(f"   {lab}: {len(v)}번 {(v>0).mean():.0%} {v.mean():+.2f} (아무 때 {w['r'+nm].mean()*100:+.2f}) 익{v[v>0].mean():+.1f} 손{v[v<=0].mean():+.1f} 상위3 빼면 {v.sort_values()[:-3].mean():+.2f}")
