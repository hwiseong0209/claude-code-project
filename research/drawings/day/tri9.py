"""셋이 포개진 자리, 오더블럭 캔들과 FVG 캔들 따로(i-m = 1, 총 4개), 크기 제한(덮인 캔들 전체 높이 = 그 직전 ATR의 lo~hi배). 매수 구간 = 겹친 곳 위 ~ 오더블럭 저점. 손절 두 가지(닿으면 / 종가)"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import lab2 as Lb, eng as E, importlib.util
src = open(f"{SP}/day/cstop.py").read(); ns = {"np": np, "F": .001}; a = src.index("def wk("); exec(src[a:src.index("rows = []")], ns); wk = ns["wk"]
MB = .35   # 왼쪽 캔들 몸통 최소(평소 캔들 높이의 35%)
LIM = {"2m": (150, 60), "5m": (100, 60), "10m": (80, 50), "15m": (60, 40), "30m": (45, 32), "60m": (35, 28)}
def run(D, iv, tk, lo=.2, hi=99, ming=.7):
    lim, wait = LIM["60m" if iv == "60mx" else iv]; O, H, L, C = (D[k].values for k in "ohlc"); n = len(C); up = C > pd.Series(C).rolling(200).mean().values; rng = np.random.default_rng(1); out = []; w = 3
    for sd in (1, -1):
        o, c = sd * np.log(O), sd * np.log(C); h, l = (np.log(H), np.log(L)) if sd > 0 else (-np.log(L), -np.log(H)); atr = pd.Series(np.r_[h[0] - l[0], np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])]).rolling(20).mean().values
        sw = np.array(sorted([(i, h[i]) for i in range(w, n-w) if h[i] == h[i-w:i+w+1].max()] + [(i, l[i]) for i in range(w, n-w) if l[i] == l[i-w:i+w+1].min()])); si, sp = sw[:, 0].astype(int), sw[:, 1]
        SH = np.array([q for q in range(w, n - w) if h[q] == h[q-w:q+w+1].max()]); big = c - o >= 1.5 * np.r_[atr[0], atr[:-1]]; OBS = [m for m in range(25, n - 1) if c[m-1] < o[m-1] and c[m] > o[m] and o[m] <= c[m-1] + 1e-9 and c[m] >= o[m-1] - 1e-9 and c[m] - o[m] > o[m-1] - c[m-1] and o[m-1] - c[m-1] >= MB * atr[m-2] and big[m:m+5].any() and (h[m-1] - l[m-1]) / atr[m-2] >= lo]; om = np.array(OBS)
        if not len(om): continue
        for i, top, bot, st, ov, bk, side, three, sz, gap in Lb.find(D, sd):
            if sz < 1.5 or gap < ming: continue
            A = atr[i-1]; lt, lb = sd * np.log(top), sd * np.log(bot); best = None
            for m in om[np.searchsorted(om, i - 1):np.searchsorted(om, i - 1, side="right")]:
                k = m - 1
                if h[k] - l[k] > (lt - lb) * hi or not big[m:min(m + 5, i + 1)].any() or (m + 1 < i and c[m+1:i].min() < l[k]): continue
                a, b = max(lb, l[k]), min(lt, h[k])
                if b - a >= -3 * A: best = (m, k, a, b)
            if best is None: continue
            m, k, a, b = best; ms = (si >= i - 150) & (si <= i - w - 1); P = sp[ms]; I_ = si[ms]; cnt, lev, tch = 0, np.nan, []
            if len(P):
                N = [(np.abs(P - p) <= .5 * A).sum() if l[k] - .25 * A <= p <= b + .25 * A else 0 for p in P]; z = int(np.argmax(N)); cnt = N[z]
                if cnt: q_ = np.abs(P - P[z]) <= .5 * A; lev = np.exp(sd * np.median(P[q_])); tch = list(I_[q_])
            et, el = np.exp(sd * b), np.exp(sd * l[k]); r = dict(tk=tk, iv=iv, sd=sd, i=i, m=m, k=k, sig=D.index[i], d=D.index[i+1], top=top, bot=bot, zb=el, zt=np.exp(sd * h[k]), et=et, lev=lev, cnt=cnt, tch=tch, three=three, gap=gap, size=(h[k] - l[k]) / (lt - lb), strict=(b - a) >= .05 * A, dist=(a - b) / A, prev=m < i - 3, trend=bool(up[i+1]) == (sd > 0), touch=False)
            q_ = SH[SH + w <= k]; ref = h[q_[-1]] if len(q_) else np.nan; ref2 = h[max(0, k-30):k].max() if k > 5 else np.nan   # 직전 고점(꺾인 고점) / 앞 30봉 최고
            dep = next((q for q in range(m, i + 2) if c[q] > h[k]), None); r['fresh'] = dep is not None and (dep + 1 > i + 1 or l[dep+1:i+2].min() > h[k]); r['bos'] = bool(c[m:i+2].max() > ref); r['bos30'] = bool(c[m:i+2].max() > ref2); r['sh'] = np.exp(sd * ref) if ref == ref else np.nan
            j = next((x for x in range(i + 2, min(n, i + 2 + wait)) if sd * ((L[x] if sd > 0 else H[x]) - et) <= 0), None)
            if j is None or j > n - 5 or sd * (O[j] - el) <= 0: out.append(r); continue
            near = H[i:j+1].max() if sd > 0 else L[i:j+1].min(); r['bosj'] = bool(c[m:j].max() > ref); r['bos30j'] = bool(c[m:j].max() > ref2); r.update(j=j, d=D.index[j], near=near, touch=True); q = np.arange(max(210, j - 1500), min(n - lim - 2, j + 1500)); q = q[up[q] == up[i+1]]; q = rng.choice(q, min(8, len(q)), replace=False) if len(q) else q
            for nm, cl in (("닿으면", False), ("종가", True)): z = wk(O, H, L, C, j, [et], el, near, sd, lim, cl); r[nm], r["e" + nm] = z; r["r" + nm] = np.mean([wk(O, H, L, C, x + 1, [None], el * C[x] / et, near * C[x] / et, sd, lim, cl)[0] for x in q]) if len(q) else np.nan
            out.append(r)
    return pd.DataFrame(out)
def job(a): D, iv, t, hi = a; r = run(D, iv, t, hi=hi); r["cap"] = hi; return r
def rs(D, rule): return D.resample(rule).agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna()
if __name__ == "__main__":
    from multiprocessing import Pool
    X = pd.read_pickle(f"{SP}/day/bars2.pkl"); X = {(t, iv): D for (t, iv), D in X.items()}
    for t in {t for t, _ in X}: X[(t, "30m")] = rs(X[(t, "15m")], "30min"); X[(t, "10m")] = rs(X[(t, "5m")], "10min")
    pd.to_pickle(X, f"{SP}/day/bars3.pkl"); J = sorted([(D, iv, t, hi) for (t, iv), D in X.items() for hi in ((1., 99) if iv != '2m' else (1.,))], key=lambda a: -len(a[0]))
    with Pool(4) as p: x = pd.concat(p.map(job, J, chunksize=2)).reset_index(drop=True)
    x["day"] = [a.date() for a in x.d]; x.to_pickle(f"{SP}/day/tri3.pkl"); T = ("닿으면", "종가")
    for cap in (1., 99):
        b = x[(x.cap == cap) & x.touch & (x.cnt >= 3) & x.trend].reset_index(drop=True); print("== 오더블럭 <= FVG" if cap == 1 else "== 크기 제한 없음", "지지저항+추세"); print("   전부   ", E.g(b, T)); print("   같은색 ", E.g(b[b.three], T)); print("   진짜 포개짐", E.g(b[b.strict], T))
        for iv in ("5m", "10m", "15m", "30m", "60m"): print("     ", iv, E.g(b[b.iv == iv], T))
    for l, f_ in (("추세 반대", lambda b: b[~b.trend & (b.cnt >= 3)]), ("지지저항 없음", lambda b: b[b.trend & (b.cnt < 3)])): print("== 오더블럭 <= FVG,", l, E.g(f_(x[(x.cap == 1) & x.touch]).reset_index(drop=True), T))
    s = x[(x.cap == 1) & (x.tk == "SOXL") & (x.cnt >= 2)]; print(s.sort_values("sig")[["iv", "sd", "sig", "zb", "zt", "bot", "top", "et", "lev", "cnt", "size", "gap", "strict", "prev", "three", "trend", "touch", "닿으면", "종가"]].assign(sig=lambda a: [t.strftime("%y-%m-%d %H:%M") for t in a.sig]).round(3).to_string())
