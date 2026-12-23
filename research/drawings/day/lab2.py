"""속슬 단타: 지지·저항 + FVG + 양옆 1/3 + 같은 색 3개 + 추세(200봉선). 3분할, 손절 첫 캔들 끝, 수수료 0.1%씩. 아무 때 = 앞뒤 1500봉 안 같은 추세·같은 시간대(정규/장외), 같은 폭"""
import sys, numpy as np, pandas as pd
F = .001
def find(D, sd):
    o, c = sd * np.log(D.o.values), sd * np.log(D.c.values); h, l = (np.log(D.h.values), np.log(D.l.values)) if sd > 0 else (-np.log(D.l.values), -np.log(D.h.values)); n = len(c); b = np.abs(c - o); atr = pd.Series(np.r_[h[0] - l[0], np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])]).rolling(20).mean().values; w = 3
    hi = np.array([i for i in range(w, n-w) if h[i] == h[i-w:i+w+1].max()]); lo = [i for i in range(w, n-w) if l[i] == l[i-w:i+w+1].min()]; sw = np.array(sorted([(i, h[i]) for i in hi] + [(i, l[i]) for i in lo])); si, sp = sw[:, 0], sw[:, 1]; out = []
    for i in range(210, n - 1):
        top, bot = l[i+1], h[i-1]; A = atr[i-1]
        if top - bot < .15 * A or c[i] <= o[i]: continue
        ps = sp[np.searchsorted(si, i - 100):np.searchsorted(si, i - w, side="right")]; ne = ps[(ps >= bot - .25 * A) & (ps <= top + .25 * A)]; ov = any((np.abs(ps - p) <= .5 * A).sum() >= 3 for p in ne); q = hi[np.searchsorted(hi, i - 150):np.searchsorted(hi, i - w)]; bk = False
        for z in q:
            r = h[z]
            if bot - .25 * A <= r <= top + .5 * A and c[i-1] < r < c[i+1]:
                m = q[np.abs(h[q] - r) <= .5 * A]
                if len(m) >= 2 and c[m.min():i].max() <= h[m].max() + .25 * A: bk = True; break
        out.append((i, np.exp(sd * top), np.exp(sd * bot), np.exp(sd * l[i-1]), ov, bk, max(b[i-1], b[i+1]) / b[i], c[i-1] > o[i-1] and c[i+1] > o[i+1], b[i] / A, (top - bot) / A))
    return out
def walk(O, H, L, C, a, lv, st, tp, sd, lim):
    pos, n = [], len(lv)
    for j in range(a, min(len(C), a + lim)):
        new = False; adv, fav = (L[j], H[j]) if sd > 0 else (H[j], L[j])
        for m, q in enumerate(lv):
            if len(pos) == m and (q is None or sd * (adv - q) <= 0):
                p = O[j] if q is None else (min(O[j], q) if sd > 0 else max(O[j], q))
                if sd * (p - st) <= 0: return None
                pos.append(p); new = True
        pn = lambda x: sum(sd * (x / p - 1) - 2 * F for p in pos) / n
        if sd * (adv - st) <= 0: return pn(st if new else (min(O[j], st) if sd > 0 else max(O[j], st))), j
        if not new and sd * (fav - tp) >= 0: return pn(max(O[j], tp) if sd > 0 else min(O[j], tp)), j
    return pn(C[j]), j
def run(D, iv, sds=(1, -1), seed=1):
    lim, wait = {"1m": (120, 60), "2m": (150, 60), "5m": (100, 60), "15m": (60, 40), "60m": (35, 28)}[iv]; O, H, L, C = (D[k].values for k in "ohlc"); n = len(C); hm = D.index.hour + D.index.minute / 60; reg = np.array((hm >= 9.5) & (hm < 16)); up = C > pd.Series(C).rolling(200).mean().values; rng = np.random.default_rng(seed); out = []
    for sd in sds:
        for i, top, bot, st, ov, bk, side, three, sz, gap in find(D, sd):
            a = i + 2; j = next((x for x in range(a, min(n - 5, a + wait)) if sd * ((L[x] if sd > 0 else H[x]) - top) <= 0), None)
            if j is None: continue
            near = H[i:j+1].max() if sd > 0 else L[i:j+1].min(); lv = [top, (top + bot) / 2, bot]; R = abs(top - st); r = dict(sd=sd, i=i, j=j, d=D.index[j], ov=ov, bk=bk, side=side, three=three, sz=sz, gap=gap, reg=reg[j], trend=bool(up[i+1]) == (sd > 0), R=R / top); q = np.arange(max(210, j - 1500), min(n - lim - 2, j + 1500)); q = q[(up[q] == up[i+1]) & (reg[q] == reg[j])]; q = rng.choice(q, min(12, len(q)), replace=False) if len(q) else q; ok = True
            for nm, tp in (("고점", near), ("2배", top + sd * 2 * R), ("3배", top + sd * 3 * R)):
                z = walk(O, H, L, C, j, lv, st, tp, sd, lim)
                if z is None: ok = False; break
                r[nm] = z[0]; r["e" + nm] = z[1]; v = [walk(O, H, L, C, m + 1, [None] + [x * C[m] / top for x in lv[1:]], st * C[m] / top, tp * C[m] / top, sd, lim) for m in q]; v = [x[0] for x in v if x]; r["r" + nm] = np.mean(v) if v else np.nan; r["w" + nm] = np.mean(np.array(v) > 0) if v else np.nan
            if ok: out.append(r)
    return pd.DataFrame(out)
def nolap(y, t="고점"):
    o = []
    for g, z in y.sort_values("j").groupby(["tk", "sd"]):
        last = -1
        for ix, j, e in zip(z.index, z.j, z["e" + t]):
            if j > last: o.append(ix); last = e
    return y.loc[o]
def f(y):
    y = nolap(y)
    return f"{len(y)}번" if len(y) < 5 else f"{len(y)}번 | " + " | ".join(f"{t} {(y[t]>0).mean():.0%} {y[t].mean()*100:+.2f} ({y['w'+t].mean():.0%} {y['r'+t].mean()*100:+.2f})" for t in ("고점", "2배", "3배"))
if __name__ == "__main__":
    SP, iv, grp = sys.argv[1:4]; X = pd.read_pickle(f"{SP}/day/bars.pkl"); tk = ["SOXL"] if grp == "s" else ["TQQQ", "NVDA", "AMD", "MU", "AVGO", "SMH", "TSM"]; xs = []
    for t in tk:
        if (t, iv) in X: x = run(X[(t, iv)], iv); x["tk"] = t; xs.append(x)
    x = pd.concat(xs).reset_index(drop=True); x.to_pickle(f"{SP}/day/g_{iv}_{grp}.pkl"); print(f"===== {iv} {'속슬' if grp == 's' else '다른 7종목'}")
    for sd, nm, w3 in ((1, "롱", "양3"), (-1, "숏", "음3")):
        z = x[x.sd == sd]; s = z.ov | z.bk; print(nm, "FVG 전부", f(z)); print("   지지·저항 겹침", f(z[s])); print("   +" + w3, f(z[s & z.three])); print("   +추세", f(z[s & z.three & z.trend])); print("   +1/3", f(z[s & z.three & z.trend & (z.side <= .4)])); print("   돌파+" + w3 + "+추세", f(z[z.bk & z.three & z.trend])); print("   " + w3 + "+추세+1/3 (지지 무관)", f(z[z.three & z.trend & (z.side <= .4)]))
