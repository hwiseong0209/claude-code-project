"""속슬 단타 + 오더블럭. 신호: FVG(가운데 몸통 ATR 1.5배 이상, 틈 ATR m배 이상), 같은 색 3개, 추세(200봉선), 지지·저항, 오더블럭.
obA = 이번 급등 바로 앞(3봉 안) 마지막 반대색 캔들이 FVG 아래쪽에 붙어 있음 / obB = 그 전 급등(몸통 1.5배)의 오더블럭이 아직 안 깨졌고 FVG와 겹침
들어가기: 나눠서(위·중간·아래 3분할) / 한번에(FVG 위에 닿자마자 전부). 손절 첫 캔들 끝. 수수료 왕복 0.2%"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import lab2 as Lb
def obs(D, sd):
    o, c = sd * np.log(D.o.values), sd * np.log(D.c.values); h, l = (np.log(D.h.values), np.log(D.l.values)) if sd > 0 else (-np.log(D.l.values), -np.log(D.h.values)); n = len(c); atr = pd.Series(np.r_[h[0] - l[0], np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])]).rolling(20).mean().values; out = []
    for m in range(25, n):
        if c[m] - o[m] >= 1.5 * atr[m-1]:
            k = next((k for k in range(m-1, m-5, -1) if c[k] < o[k]), None)
            if k is not None: out.append((m, k, l[k], h[k]))
    return out, c, l, h, o, atr
def run(D, iv, tk):
    lim, wait = {"5m": (100, 60), "15m": (60, 40), "60m": (35, 28)}[iv]; O, H, L, C = (D[k].values for k in "ohlc"); n = len(C); hm = D.index.hour + D.index.minute / 60; reg = np.array((hm >= 9.5) & (hm < 16)); up = C > pd.Series(C).rolling(200).mean().values; rng = np.random.default_rng(1); out = []
    for sd in (1, -1):
        B, c, l, h, o, atr = obs(D, sd); bm = np.array([b[0] for b in B])
        for i, top, bot, st, ov, bk, side, three, sz, gap in Lb.find(D, sd):
            if sz < 1.5 or gap < .5: continue
            A = atr[i-1]; lt, lb = sd * np.log(top), sd * np.log(bot); k = next((k for k in range(i-2, i-5, -1) if c[k] < o[k]), None); obA = k is not None and h[k] >= lb - .25 * A; ob_lo = l[k] if k is not None else np.nan; obB = False
            for q in range(np.searchsorted(bm, i - 200), np.searchsorted(bm, i - 2)):
                m, kk, zl, zh = B[q]
                if zl <= lt and zh >= lb - .25 * A and c[m:i].min() >= zl: obB = True; break
            a = i + 2; j = next((x for x in range(a, min(n - 5, a + wait)) if sd * ((L[x] if sd > 0 else H[x]) - top) <= 0), None)
            if j is None: continue
            near = H[i:j+1].max() if sd > 0 else L[i:j+1].min(); R = abs(top - st); r = dict(tk=tk, iv=iv, sd=sd, i=i, j=j, d=D.index[j], sig=D.index[i], top=top, bot=bot, st=st, near=near, k=k, ov=ov, bk=bk, three=three, sz=sz, gap=gap, obA=obA, obB=obB, reg=reg[j], trend=bool(up[i+1]) == (sd > 0), R=R / top); q = np.arange(max(210, j - 1500), min(n - lim - 2, j + 1500)); q = q[(up[q] == up[i+1]) & (reg[q] == reg[j])]; q = rng.choice(q, min(10, len(q)), replace=False) if len(q) else q; ok = True
            for en, lv in (("나눠", [top, (top + bot) / 2, bot]), ("한번", [top])):
                for nm, tp in (("고점", near), ("2배", top + sd * 2 * R), ("3배", top + sd * 3 * R)):
                    z = Lb.walk(O, H, L, C, j, lv, st, tp, sd, lim)
                    if z is None: ok = False; break
                    r[en + nm] = z[0]; r["e" + en + nm] = z[1]; v = [Lb.walk(O, H, L, C, m + 1, [None] + [x * C[m] / top for x in lv[1:]], st * C[m] / top, tp * C[m] / top, sd, lim) for m in q]; v = [x[0] for x in v if x]; r["r" + en + nm] = np.mean(v) if v else np.nan
                if not ok: break
            if ok: out.append(r)
    return pd.DataFrame(out)
if __name__ == "__main__":
    from multiprocessing import Pool
    X = pd.read_pickle(f"{SP}/day/bars2.pkl"); J = [(D, iv, t) for (t, iv), D in X.items()]
    with Pool() as p: x = pd.concat(p.starmap(run, J, chunksize=1))
    x = x.reset_index(drop=True); x.to_pickle(f"{SP}/day/ob.pkl"); print(len(x))
