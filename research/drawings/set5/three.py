"""캔들 3개 같은 색 + 추세(250일선). 롱 = 양봉 3개·상승장, 숏 = 음봉 3개·하락장. 자리: 겹침(앞 100봉 스윙 3개 이상이 ATR 0.5배 안) / 돌파(고점 2번 막힌 선을 가운데 캔들이 뚫음).
로그 가격으로 바꿔 숏은 거울로 찾음. 3분할, 손절 첫 캔들 끝, 익절 직전 고점·지수 10%. 3배 매일 재조정, 수수료 뺌. 아무 날 = 앞뒤 2년 안 같은 추세 상태인 날, 같은 폭"""
import sys, numpy as np, pandas as pd
SP, k = sys.argv[1], sys.argv[2]; sys.path.insert(0, f"{SP}/sf"); import run as R
F = .001
def walk(A, a, lv, st, tp, sd, lim=130):
    O, H, L, C, P = A; v, pos, n = 1.0, [], len(lv)
    for j in range(a, min(len(C), a + lim)):
        lev = lambda q: v * (1 + 3 * sd * (q / P[j] - 1)); new = False; adv, fav = (L[j], H[j]) if sd > 0 else (H[j], L[j])
        for m, q in enumerate(lv):
            if len(pos) == m and (q is None or sd * (adv - q) <= 0):
                px = O[j] if q is None else (min(O[j], q) if sd > 0 else max(O[j], q))
                if sd * (px - st) <= 0: return None
                pos.append(lev(px)); new = True
        pn = lambda q: sum(lev(q) * (1 - F) / (p * (1 + F)) - 1 for p in pos) / n
        if sd * (adv - st) <= 0: return pn(st if new else (min(O[j], st) if sd > 0 else max(O[j], st))), j
        if not new and sd * (fav - tp) >= 0: return pn(max(O[j], tp) if sd > 0 else min(O[j], tp)), j
        v = lev(C[j])
    return pn(C[j]), j
def find(B, sd, look, w, brk_tol):
    o, c = sd * np.log(B.o.values), sd * np.log(B.c.values); h, l = (np.log(B.h.values), np.log(B.l.values)) if sd > 0 else (-np.log(B.l.values), -np.log(B.h.values)); n = len(c); b = np.abs(c - o); atr = pd.Series(np.r_[h[0] - l[0], np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])]).rolling(20).mean().values
    hi = np.array([i for i in range(w, n-w) if h[i] == h[i-w:i+w+1].max()]); lo = [i for i in range(w, n-w) if l[i] == l[i-w:i+w+1].min()]; sw = np.array(sorted([(i, h[i]) for i in hi] + [(i, l[i]) for i in lo])); si, sp = sw[:, 0], sw[:, 1]; out = []
    for i in range(max(30, min(look, 110)), n - 1):
        top, bot = l[i+1], h[i-1]
        if top - bot < .15 * atr[i] or c[i] <= o[i]: continue
        ps = sp[np.searchsorted(si, i - 100):np.searchsorted(si, i - w, side="right")]; ne = ps[(ps >= bot - .25 * atr[i]) & (ps <= top + .25 * atr[i])]; ov = any((np.abs(ps - p) <= .5 * atr[i]).sum() >= 3 for p in ne); q = hi[(hi >= i - look) & (hi <= i - w - 1)]; bk = False
        for z in q:
            r = h[z]
            if bot <= r + .003 and r <= top + .03 and c[i-1] < r < c[i+1]:
                m = q[np.abs(h[q] - r) <= brk_tol]
                if len(m) >= 2 and c[m.min():i].max() <= h[m].max() + .005: bk = True; break
        out.append(dict(i=i, top=np.exp(sd * top), bot=np.exp(sd * bot), st=np.exp(sd * l[i-1]), ov=ov, bk=bk, side=max(b[i-1], b[i+1]) / b[i], three=c[i-1] > o[i-1] and c[i+1] > o[i+1]))
    return out
if __name__ == "__main__":
    D, W, _ = R.load(SP, k); D = D[D.index >= "1997"]; W = W[W.index >= "1997"]; A = [D[c].values for c in "ohlc"] + [D.c.shift(1).values]; O, H, L, C, P = A; ix = D.index; ma = D.c.rolling(250).mean().values; up = C > ma; rows = []; rng = np.random.default_rng(3); n = len(C)
    for tf, B, look, w, tol, win in (("일봉", D, 250, 4, .01, 60), ("주봉", W, 104, 4, .015, 130)):
        for sd in (1, -1):
            for s in find(B, sd, look, w, tol):
                if not (s["ov"] or s["bk"]) or B.index[s["i"]] < pd.Timestamp("2000"): continue
                top, bot, st = s["top"], s["bot"], s["st"]; a = ix.searchsorted(B.index[s["i"]+1], side="right"); a0 = a - 1; j = next((x for x in range(a, min(n, a + win)) if sd * ((L[x] if sd > 0 else H[x]) - top) <= 0), None)
                if j is None or j + 5 > n: continue
                near = H[a-3:j+1].max() if sd > 0 else L[a-3:j+1].min(); far = top * (1 + sd * .1); r = dict(k=k, tf=tf, sd=sd, d=ix[j], j=j, trend=bool(up[a0]) == (sd > 0), **{x: s[x] for x in ("ov", "bk", "side", "three")}); lv = [top, (top + bot) / 2, bot]; ok = True; lo, hi = max(260, j - 500), min(n - 132, j + 500); q = np.arange(lo, hi) if hi > lo else np.array([], int); q = q[up[q] == up[a0]]; q = rng.choice(q, min(20, len(q)), replace=False) if len(q) else q
                for nm, tp in (("고점", near), ("10%", far)):
                    z = walk(A, j, lv, st, tp, sd)
                    if z is None: ok = False; break
                    r[nm] = z[0]; r["e" + nm] = z[1]; v = [walk(A, m + 1, [None] + [x * C[m] / top for x in lv[1:]], st * C[m] / top, tp * C[m] / top, sd) for m in q]; v = [x[0] for x in v if x]; r["r" + nm] = np.mean(v) if v else np.nan; r["w" + nm] = np.mean(np.array(v) > 0) if v else np.nan
                if ok: rows.append(r)
    pd.DataFrame(rows).to_pickle(f"{SP}/sf/three_{k}.pkl")
