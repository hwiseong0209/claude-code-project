"""익절 = FVG 높이의 n배. A: 매수가에서 n배 / B: FVG 끝(롱은 위쪽)에서부터 위로 n배. 비교: 직전 고점. 손절 오더블럭 저점(닿으면/종가)"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri5 as T3, part as Pt
TPS = {"직전고점": None, "A1": 1, "A2": 2, "A3": 3, "B2": -2}
def job(a):
    D, q = a; O, H, L, C = (D[k].values for k in "ohlc"); up = C > pd.Series(C).rolling(200).mean().values; rng = np.random.default_rng(5); out = []
    for r in q.itertuples():
        j, sd, lim = int(r.j), int(r.sd), Pt.LIM[r.iv]; px = min(O[j], r.et) if sd > 0 else max(O[j], r.et); f = abs(r.top - r.bot); d = dict(tk=r.tk, sd=sd, j=j, d=r.d, day=r.day, iv=r.iv, sig=r.sig, idx=r.Index, rr=2 * f / max(abs(px - r.zb), 1e-9)); w = np.arange(max(210, j - 1500), min(len(C) - lim - 2, j + 1500)); w = w[up[w] == (r.trend == (sd > 0))]; w = rng.choice(w, min(8, len(w)), replace=False) if len(w) else w
        for n, m in TPS.items():
            tp = r.near if m is None else px + sd * m * f if m > 0 else r.top - sd * m * f
            for cl in (0, 1):
                nm = n + ("종" if cl else ""); d[nm] = Pt.wk(O, H, L, C, j, px, r.zb, tp, None, sd, lim, cl); z = [Pt.wk(O, H, L, C, e + 1, C[e], r.zb * C[e] / px, tp * C[e] / px, None, sd, lim, cl) for e in w]; d["r" + nm] = np.mean(z) if len(z) else np.nan
        out.append(d)
    return pd.DataFrame(out)
if __name__ == "__main__":
    from multiprocessing import Pool
    x = pd.read_pickle(f"{SP}/day/les.pkl"); x = x[(x.cap == 1) & x.touch]; X = pd.read_pickle(f"{SP}/day/bars5.pkl"); J = [(X[(t, iv)] if iv in ("5m", "60mx") else T3.rs(X[(t, "5m")], iv[:-1] + "min"), q) for (t, iv), q in x.groupby(["tk", "iv"])]
    with Pool(4) as p: y = pd.concat(p.map(job, J, chunksize=1)).set_index("idx")
    y = y.join(x[["cnt", "trend", "strict", "fresh", "bosj", "e종가", "three"]]); y["bosj"] = y.bosj.astype(bool); y.to_pickle(f"{SP}/day/tp2.pkl")
    def nolap(q):
        keep = []
        for g, z in q.sort_values("j").groupby(["tk", "iv", "sd"]):
            last = -1
            for ix, j, e in zip(z.index, z.j, z["e종가"]):
                if j > last: keep.append(ix); last = e
        return q.loc[keep]
    def g(q, n): v = q[n].astype(float) * 100; d = (v - q["r" + n] * 100).groupby(q.day).mean(); s = v.sort_values(); return f"{(v>0).mean():.0%} {v.mean():+.2f} ({q['r'+n].mean()*100:+.2f}) 익{v[v>0].mean():+.1f} 손{v[v<=0].mean():+.1f} t{d.mean()/d.std()*len(d)**.5:.1f} 상3빼{s[:-3].mean():+.2f}"
    b = y.trend & (y.cnt >= 3)
    for l, q in (("확정 모양", y[y.strict & b]), ("확정+강의 둘 다", y[y.strict & b & y.fresh & y.bosj]), ("붙기만 포함", y[b]), ("넓게 전부", y), ("속슬 확정", y[y.strict & b & (y.tk == "SOXL")]), ("속슬 넓게", y[y.tk == "SOXL"])):
        q = nolap(q); print("==", l, len(q), "손익비", round(q.rr.median(), 1))
        for n in TPS: print("   ", n, "| 닿으면", g(q, n), "| 종가", g(q, n + "종"))
    q = nolap(y[y.strict & b]); print("봉별 A2종", {iv: (len(z), f"{(z['A2종']>0).mean():.0%} {z['A2종'].mean()*100:+.2f} ({z['rA2종'].mean()*100:+.2f})") for iv, z in q.groupby("iv")}); print("앞 절반/뒤", [(len(z), round(z["A2종"].mean() * 100, 2), round(z["A2"].mean() * 100, 2)) for z in (q[q.d < "2025-12-20"], q[q.d >= "2025-12-20"])])
    for t, s, iv in (("SNDK", "2026-09-01 11:30", "15m"), ("SOXL", "2025-03-12 08:30", "10m")): print(t, (y[(y.tk == t) & (y.sig == pd.Timestamp(s, tz="America/New_York")) & (y.iv == iv)][["A2", "A2종", "B2", "B2종"]] * 100).round(2).to_string())
