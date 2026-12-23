"""속스, 프리장·애프터 포함. 캔들이 이어진 구간만(오더블럭 20봉 전~진입까지 5분봉 95% 이상 있음). 조건을 하나씩 풀 때 몇 개, 결과(속슬 3배)"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import pipe as P, tri7 as T3, stp as S, part as Pt, lev, cgap as G
def job(a):
    t, iv, D, D5 = a; x = T3.run(D, iv, t, hi=99)
    if not len(x) or "j" not in x: return pd.DataFrame()
    x = x[x.touch.astype(bool)].reset_index(drop=True); O, H, L, C = (D[k].values for k in "ohlc"); I = D.index; up = C > pd.Series(C).rolling(200).mean().values; at = pd.Series(H - L).rolling(20).mean().values; rng = np.random.default_rng(11); mi = 60 if iv == "60mx" else int(iv[:-1]); out = []
    T5 = D5.index; hv = np.zeros(len(T5)); 
    for r in x.itertuples():
        j, sd, i, k = int(r.j), int(r.sd), int(r.i), int(r.k); lim = Pt.LIM[iv]; px = min(O[j], r.et) if sd > 0 else max(O[j], r.et); lo, hi = min(r.top, r.bot), max(r.top, r.bot); tp = (lo if sd > 0 else hi) + sd * 2 * (hi - lo); z1 = min(r.zb, L[i-1]) if sd > 0 else max(r.zb, H[i-1])
        a_, b_ = I[max(0, k - 20)], I[j]; n = ((T5 >= a_) & (T5 <= b_)).sum(); g = pd.date_range(a_.floor("5min"), b_, freq="5min"); m = g.hour * 60 + g.minute; need = ((m >= 240) & (m < 1200) & np.isin(g.date, np.unique(T5[(T5 >= a_) & (T5 <= b_)].date))).sum(); w = np.arange(max(210, j - 1500), min(len(C) - lim - 2, j + 1500)); w = w[up[w] == (r.trend == (sd > 0))]; w = rng.choice(w, min(40, len(w)), replace=False) if len(w) else w
        d = dict(px=px, tp=tp, z1=z1, atr=at[j-1], full=n / max(1, need), day=I[j].date(), cover=max(0, min(H[i], hi) - max(L[i], lo)) / (hi - lo), n=I[i-1].date() != I[i+1].date(), gapb=i - int(r.m)); d["깊닿"] = S.go("a", 0, O, H, L, C, j, px, z1, tp, 0, 0, sd, lim); d["r깊닿"] = np.mean([S.go("a", 0, *(q[e+1:e+1+lim] * px / C[e] for q in (O, H, L, C)), 0, px, z1, tp, 0, 0, sd, lim) for e in w]) if len(w) else np.nan; out.append(d)
    y = pd.concat([x[["tk", "iv", "sd", "i", "m", "k", "j", "sig", "d", "top", "bot", "zb", "zt", "cnt", "trend", "strict", "size", "three", "e종가"]], pd.DataFrame(out)], axis=1); y["real"] = y.n | (y.cover < .95); return y
if __name__ == "__main__":
    from multiprocessing import Pool
    t, k = sys.argv[2], float(sys.argv[3]); X, _ = P.frames(t, "A", pd.read_pickle(f"{SP}/day/bars4.pkl")); D5 = X[(t, "5m")]; J = [(t, iv, X[(t, iv)] if iv in ("5m", "60mx") else D5.resample(iv[:-1] + "min").agg(P.ag).dropna(), D5) for iv in ("5m", "10m", "15m", "30m", "60mx")]
    with Pool(4) as p: y = pd.concat(p.map(job, J, chunksize=1)).reset_index(drop=True)
    y.to_pickle(f"{SP}/day/ext_{t}.pkl"); pd.to_pickle({a[1]: a[2] for a in J}, f"{SP}/day/extX_{t}.pkl"); y = lev.lev(y.assign(**{c: 0. for n in ("닿", "반", "끝", "깊반", "깊끝") for c in (n, "r" + n)}), k); q = y[~y.real & (y.full >= .95)]; print(t, "닿은 자리", len(y), "캔들갭+이어진 구간", len(q), "2026년", int((q.d >= "2026").sum()))
    for l, b in (("규칙 전부", q[q.strict & (q["size"] <= 1) & q.trend & (q.cnt >= 3)]), ("오더블럭 1.5배까지", q[q.strict & (q["size"] <= 1.5) & q.trend & (q.cnt >= 3)]), ("오더블럭 2배까지", q[q.strict & (q["size"] <= 2) & q.trend & (q.cnt >= 3)]), ("2배+붙기만", q[(q["size"] <= 2) & q.trend & (q.cnt >= 3)]), ("2배+겹침, 추세 안 봄", q[q.strict & (q["size"] <= 2) & (q.cnt >= 3)]), ("2배+겹침, 추세·지지 안 봄", q[q.strict & (q["size"] <= 2)]), ("2배+붙기만, 추세·지지 안 봄", q[q["size"] <= 2])): b = S.nolap(b); print(f"  {l:18s}", G.g(b, "깊닿"), "| 4봉", G.g(b[b.gapb <= 4], "깊닿")[:22])
