"""데이터 고친 뒤 전체 과정 한 번에. 쓰임: pipe.py SP <A|R> <이름> 티커,티커   A = 프리장·애프터 포함(엉뚱한 체결 정리), R = 정규장만"""
import sys, os, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri7 as T3, part as Pt, stp as S, cgap as G
R_ = "/home/user/quant/data/"; ag = dict(o="first", h="max", l="min", c="last", v="sum"); T3.LIM["60mx"] = T3.LIM["60m"]
def clean(d):
    """장 밖 봉만. 종가가 앞뒤 5봉 중간값에서 봉평균 4배 넘게 벗어나면 앞 종가로, 꼬리·시가는 앞·이·다음 종가 범위 + 봉평균 2배까지만"""
    hm = d.index.hour * 60 + d.index.minute; ext = (hm < 570) | (hm >= 960); A = (d.h - d.l).rolling(50, min_periods=5).median().bfill(); c = d.c.copy(); med = c.rolling(5, center=True, min_periods=3).median(); bad = ext & ((c - med).abs() > 4 * A); c = c.mask(bad, med)
    first = np.r_[True, d.index[1:].date != d.index[:-1].date]; pv = c.shift(1).where(~first, c); nx = c.shift(-1).where(~np.r_[first[1:], True], c); up = np.maximum(np.maximum(pv, c), nx) + 2 * A; dn = np.minimum(np.minimum(pv, c), nx) - 2 * A
    q = d.copy(); q["c"] = c; q["o"] = d.o.where(~ext, d.o.clip(dn, up)); q["h"] = d.h.where(~ext, np.minimum(d.h, up)); q["l"] = d.l.where(~ext, np.maximum(d.l, dn)); q["h"] = q[["o", "h", "c"]].max(axis=1); q["l"] = q[["o", "l", "c"]].min(axis=1); return q, float((ext & ((d.h > up) | (d.l < dn) | bad)).sum() / ext.sum())
def load(t, Y):
    f = next(f for f in ("1m", "5m") if os.path.exists(f"{R_}stock_{t}_{f}.parquet")); d = pd.read_parquet(f"{R_}stock_{t}_{f}.parquet"); d.index = d.index.tz_convert("America/New_York"); d = d.rename(columns=dict(open="o", high="h", low="l", close="c", volume="v"))[list("ohlcv")].resample("5min").agg(ag).dropna(subset=["o"]); y = Y.get((t, "5m")); d = pd.concat([d, y[y.index > d.index[-1]][list("ohlcv")]]) if y is not None else d
    hm = d.index.hour * 60 + d.index.minute; return d[(hm >= 240) & (hm < 1200)]
def frames(t, var, Y):
    d = load(t, Y); q, p = clean(d); hm = q.index.hour * 60 + q.index.minute; q = q[(hm >= 570) & (hm < 960)] if var == "R" else q
    X = {(t, "5m"): q}; X[(t, "60mx")] = q.resample("60min", offset="30min" if var == "R" else "0min").agg(ag).dropna(subset=["o"]); return X, p
def one(a):
    t, iv, D = a; x = T3.run(D, iv, t, hi=1.); 
    if not len(x): return None
    x = x[x.touch.astype(bool) & x.strict & ((x.trend & (x.cnt >= 3)) | (os.environ.get('LOOSE') == '1'))].reset_index(drop=True)
    if not len(x): return None
    O, H, L, C = (D[k].values for k in "ohlc"); up = C > pd.Series(C).rolling(200).mean().values; at = pd.Series(H - L).rolling(20).mean().values; rng = np.random.default_rng(11); I = D.index; out = []
    for r in x.itertuples():
        j, sd, i = int(r.j), int(r.sd), int(r.i); lim = Pt.LIM[iv]; px = min(O[j], r.et) if sd > 0 else max(O[j], r.et); lo, hi = min(r.top, r.bot), max(r.top, r.bot); tp = (lo if sd > 0 else hi) + sd * 2 * (hi - lo); A = at[j-1]; d = dict(px=px, tp=tp, atr=A, day=I[j].date(), cover=max(0, min(H[i], hi) - max(L[i], lo)) / (hi - lo), n=I[i-1].date() != I[i+1].date(), gap=i - int(r.m), hm=I[j].hour * 60 + I[j].minute); w = np.arange(max(210, j - 1500), min(len(C) - lim - 2, j + 1500)); w = w[up[w] == (r.trend == (sd > 0))]; w = rng.choice(w, min(60, len(w)), replace=False) if len(w) else w
        z1 = min(r.zb, L[i-1]) if sd > 0 else max(r.zb, H[i-1]); d["z1"] = z1; d["deeper"] = z1 != r.zb
        for n, k, b, zz in (("반", "a", .5, r.zb), ("끝", "c", 0, r.zb), ("닿", "a", 0, r.zb), ("깊닿", "a", 0, z1), ("깊반", "a", .5, z1), ("깊끝", "c", 0, z1)): d[n] = S.go(k, b, O, H, L, C, j, px, zz, tp, A, 0, sd, lim); d["r" + n] = np.mean([S.go(k, b, O[e+1:e+1+lim] * px / C[e], H[e+1:e+1+lim] * px / C[e], L[e+1:e+1+lim] * px / C[e], C[e+1:e+1+lim] * px / C[e], 0, px, zz, tp, A, 0, sd, lim) for e in w]) if len(w) else np.nan
        out.append(d)
    y = pd.concat([x[["tk", "iv", "sd", "i", "m", "k", "j", "sig", "d", "top", "bot", "zb", "zt", "cnt", "trend", "fresh", "bosj", "e종가"]], pd.DataFrame(out)], axis=1); y["real"] = y.n | (y.cover < .95); return S.nolap(y)
def report(y):
    y = y[~y.real]
    for l, a in (("전부", y), ("앞 1년", y[y.d < "2025-12-20"]), ("최근 1년", y[y.d >= "2025-12-20"])) + ((("속슬", y[y.tk == "SOXL"]), ("속슬 빼고", y[y.tk != "SOXL"])) if (y.tk == "SOXL").any() else ()):
        for m, b in (("캔들갭", a), ("캔들갭+4봉", a[a.gap <= 4])):
            print("==", l, m, "더 깊어진 자리", int(b.deeper.sum()), "/", len(b))
            for n in ("닿", "반", "깊닿", "깊반", "깊끝"): print("    ", n, G.g(b, n))
if __name__ == "__main__":
    from multiprocessing import Pool
    var, name, tk = sys.argv[2], sys.argv[3], sys.argv[4].split(","); Y = pd.read_pickle(f"{SP}/day/bars4.pkl"); X = {}; P = []
    for t in tk: a, p = frames(t, var, Y); X.update(a); P.append(p)
    J = [(t, iv, X[(t, iv)] if iv in ("5m", "60mx") else T3.rs(X[(t, "5m")], iv[:-1] + "min")) for t in tk for iv in ("5m", "10m", "15m", "30m", "60mx")]; J.sort(key=lambda a: -len(a[2]))
    with Pool(int(sys.argv[5]) if len(sys.argv) > 5 else 4) as p: y = pd.concat([z for z in p.map(one, J, chunksize=1) if z is not None]).sort_values("d").reset_index(drop=True)
    y.to_pickle(f"{SP}/day/pipe_{name}.pkl"); pd.to_pickle(X, f"{SP}/day/pipeX_{name}.pkl"); print(name, "고친 장밖 봉", f"{np.mean(P):.1%}", len(y)); report(y)
