"""셋이 진짜로 포개진 자리. 오더블럭 = 장악형 두 캔들 중 덮인 캔들 전체(꼬리 포함), 뒤 3봉 안에 몸통 1.5배(ATR) 큰 캔들이 나와야 함, 그 뒤 종가로 안 깨짐, 200봉 안.
포개짐 = FVG와 오더블럭이 겹친 폭이 둘 중 좁은 쪽의 25% 이상. 지지·저항 = 앞 150봉 스윙 점 3개 이상이 ATR 0.5배 안에 모인 가격이 겹친 칸(위아래 ATR 0.25배) 안"""
import sys, numpy as np, pandas as pd, time
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import lab2 as Lb, eng as E
def run(D, iv, tk):
    lim, wait = {"5m": (100, 60), "15m": (60, 40), "60m": (35, 28)}[iv]; O, H, L, C = (D[k].values for k in "ohlc"); n = len(C); up = C > pd.Series(C).rolling(200).mean().values; rng = np.random.default_rng(1); out = []; w = 3
    for sd in (1, -1):
        o, c = sd * np.log(O), sd * np.log(C); h, l = (np.log(H), np.log(L)) if sd > 0 else (-np.log(L), -np.log(H)); atr = pd.Series(np.r_[h[0] - l[0], np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])]).rolling(20).mean().values
        sw = np.array(sorted([(i, h[i]) for i in range(w, n-w) if h[i] == h[i-w:i+w+1].max()] + [(i, l[i]) for i in range(w, n-w) if l[i] == l[i-w:i+w+1].min()])); si, sp = sw[:, 0].astype(int), sw[:, 1]
        big = c - o >= 1.5 * np.r_[atr[0], atr[:-1]]; OBS = [(m, m - 1) for m in range(25, n - 1) if c[m-1] < o[m-1] and c[m] > o[m] and o[m] <= c[m-1] + .05 * atr[m-1] and c[m] >= o[m-1] and big[m:m+4].any()]; om = np.array([a for a, _ in OBS])
        for i, top, bot, st, ov, bk, side, three, sz, gap in Lb.find(D, sd):
            if sz < 1.5 or gap < 1: continue
            A = atr[i-1]; lt, lb = sd * np.log(top), sd * np.log(bot); best = None
            for q in range(np.searchsorted(om, i - 200), np.searchsorted(om, i, side="right")):
                m, k = OBS[q]
                if not big[m:min(m + 4, i + 1)].any() or (m + 1 < i and c[m+1:i].min() < l[k]): continue
                a, b = max(lb, l[k]), min(lt, h[k])
                if b - a >= .25 * min(lt - lb, h[k] - l[k]): best = (m, k, a, b)
            if best is None: continue
            m, k, a, b = best; ps = [(s_, p) for s_, p in zip(si, sp) if i - 150 <= s_ <= i - w - 1]; P = np.array([p for _, p in ps]); lev = None; cnt = 0; tch = []
            if len(P):
                N = [(np.abs(P - p) <= .5 * A).sum() if a - .25 * A <= p <= b + .25 * A else 0 for p in P]; z = int(np.argmax(N)); cnt = N[z]
                if cnt: near_ = np.abs(P - P[z]) <= .5 * A; lev = np.median(P[near_]); tch = [ps[y][0] for y in np.where(near_)[0]]
            j = next((x for x in range(i + 2, min(n - 5, i + 2 + wait)) if sd * ((L[x] if sd > 0 else H[x]) - top) <= 0), None)
            if j is None: continue
            near = H[i:j+1].max() if sd > 0 else L[i:j+1].min(); pb = np.exp(sd * min(l[k], sd * np.log(st))); r = dict(tk=tk, iv=iv, sd=sd, i=i, j=j, m=m, k=k, d=D.index[j], sig=D.index[i], top=top, bot=bot, st=st, near=near, zb=np.exp(sd * l[k]), zt=np.exp(sd * h[k]), lev=np.exp(sd * lev) if lev is not None else np.nan, cnt=cnt, tch=tch, three=three, gap=gap, prev=m < i - 3, trend=bool(up[i+1]) == (sd > 0)); q = np.arange(max(210, j - 1500), min(n - lim - 2, j + 1500)); q = q[up[q] == up[i+1]]; q = rng.choice(q, min(8, len(q)), replace=False) if len(q) else q; ok = True
            for nm, lv, tp, s_ in (("한번고점", [top], near, st), ("한번2배", [top], top + sd * 2 * abs(top - st), st), ("오끝", [top], near, pb)):
                z = Lb.walk(O, H, L, C, j, lv, s_, tp, sd, lim)
                if z is None: ok = False; break
                r[nm] = z[0]; r["e" + nm] = z[1]; v = [Lb.walk(O, H, L, C, a_ + 1, [None], s_ * C[a_] / top, tp * C[a_] / top, sd, lim) for a_ in q]; v = [x[0] for x in v if x]; r["r" + nm] = np.mean(v) if v else np.nan
            if ok: out.append(r)
    return pd.DataFrame(out)
if __name__ == "__main__":
    from multiprocessing import Pool
    X = pd.read_pickle(f"{SP}/day/bars2.pkl"); J = sorted([(D, iv, t) for (t, iv), D in X.items()], key=lambda a: -len(a[0]))
    with Pool(4) as p: x = pd.concat(p.starmap(run, J, chunksize=1)).reset_index(drop=True)
    x["day"] = [a.date() for a in x.d]; x.to_pickle(f"{SP}/day/tri.pkl"); T = ("한번고점", "오끝", "한번2배")
    for iv in ("5m", "15m", "60m"):
        b = x[x.iv == iv]; print("=====", iv, len(b)); print("  포개짐 전부            ", E.g(b, T)); q = b[b.cnt >= 3]; print("  +지지저항              ", E.g(q, T)); print("  +지지저항+추세          ", E.g(q[q.trend], T)); print("  +지지저항+같은색        ", E.g(q[q.three], T)); print("  +지지저항+추세+같은색    ", E.g(q[q.trend & q.three], T)); print("  +지지저항+추세 예전 OB만 ", E.g(q[q.trend & q.prev], T))
    s = x[(x.tk == "SOXL") & (x.cnt >= 3)]; print(s.sort_values(["iv", "d"])[["iv", "sd", "sig", "d", "m", "i", "j", "zb", "zt", "bot", "top", "lev", "cnt", "three", "trend", "prev", "한번고점"]].assign(sig=lambda a: [t.strftime("%y-%m-%d %H:%M") for t in a.sig], d=lambda a: [t.strftime("%m-%d %H:%M") for t in a.d]).round(3).to_string())
