"""익절 = FVG 구간을 두 배로 늘린 곳(FVG 시작에서 높이 2배). 손절 4가지. 아무 때 비교는 자리마다 120번 뽑음. + 손절선 닿은 봉이 되돌아온 비율을 아무 때와 비교"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri5 as T3, part as Pt, stp as S
K = [("닿으면", "a", 0), ("봉절반아래", "a", .5), ("봉1배아래", "a", 1.), ("캔들끝", "c", 0), ("캔들끝+비상", "e", 1.)]
def job(z):
    D, q = z; O, H, L, C = (D[k].values for k in "ohlc"); up = C > pd.Series(C).rolling(200).mean().values; at = pd.Series(H - L).rolling(20).mean().values; rng = np.random.default_rng(11); out = []
    for r in q.itertuples():
        j, sd, lim = int(r.j), int(r.sd), Pt.LIM[r.iv]; px = min(O[j], r.et) if sd > 0 else max(O[j], r.et); f = abs(r.top - r.bot); near, far = (min(r.top, r.bot), max(r.top, r.bot)) if sd > 0 else (max(r.top, r.bot), min(r.top, r.bot)); A = at[j-1]
        d = dict(tk=r.tk, sd=sd, j=j, d=r.d, day=r.day, iv=r.iv, sig=r.sig, idx=r.Index, px=px, zb=r.zb, atr=A); w = np.arange(max(210, j - 1500), min(len(C) - lim - 2, j + 1500)); w = w[up[w] == (r.trend == (sd > 0))]; w = rng.choice(w, min(120, len(w)), replace=False) if len(w) else w
        def touch(O, H, L, C, a, tp):
            s = next((x for x in range(a, min(len(C), a + lim)) if sd * ((L[x] if sd > 0 else H[x]) - r.zb) <= 0), None); t = next((x for x in range(a + 1, min(len(C), a + lim)) if sd * ((H[x] if sd > 0 else L[x]) - tp) >= 0), None)
            if s is None or (t is not None and t < s): return None
            deep = np.nan if t is None else max(sd * (r.zb - (L[s:t+1] if sd > 0 else H[s:t+1]))) / A
            return float(sd * (C[s] - r.zb) > 0), float(t is not None), float(t is not None and deep <= .5)
        for tn, tp in (("M", px + sd * 2 * f), ("F", near + sd * 2 * f)):
            d["tp" + tn] = tp
            for n, k, b in K:
                d[tn + n] = S.go(k, b, O, H, L, C, j, px, r.zb, tp, A, 0, sd, lim)
                if tn == "F" or n == "캔들끝": d["r" + tn + n] = np.mean([S.go(k, b, O[e+1:e+1+lim] * px / C[e], H[e+1:e+1+lim] * px / C[e], L[e+1:e+1+lim] * px / C[e], C[e+1:e+1+lim] * px / C[e], 0, px, r.zb, tp, A, 0, sd, lim) for e in w]) if len(w) else np.nan
        t_ = touch(O, H, L, C, j, d["tpF"]); d["t"] = t_ is not None; d["tb"], d["tl"], d["tn"] = t_ or (np.nan,) * 3; rt = [touch(O[e+1:e+1+lim] * px / C[e], H[e+1:e+1+lim] * px / C[e], L[e+1:e+1+lim] * px / C[e], C[e+1:e+1+lim] * px / C[e], 0, d["tpF"]) for e in w[:60]]; rt = [v for v in rt if v]; d["rn"] = len(rt); d["rb"], d["rl"], d["rnn"] = (np.sum(rt, axis=0) if rt else (0, 0, 0)); out.append(d)
    return pd.DataFrame(out)
if __name__ == "__main__":
    from multiprocessing import Pool
    x = pd.read_pickle(f"{SP}/day/les.pkl"); x = x[(x.cap == 1) & x.touch & x.strict & x.trend & (x.cnt >= 3)]; x = x[x.tk.isin(["SOXL", "MU", "SNDK", "TQQQ", "QQQ", "NVDA", "AMD", "AVGO"])]; X = pd.read_pickle(f"{SP}/day/bars5.pkl"); J = [(X[(t, iv)] if iv in ("5m", "60mx") else T3.rs(X[(t, "5m")], iv[:-1] + "min"), q) for (t, iv), q in x.groupby(["tk", "iv"])]
    with Pool(4) as p: y = pd.concat(p.map(job, J, chunksize=1)).set_index("idx")
    y = S.nolap(y.join(x[["e종가"]])); y.to_pickle(f"{SP}/day/stp2.pkl")
    for l, q in (("전부", y), ("속슬", y[y.tk == "SOXL"]), ("최근 1년", y[y.d >= "2025-12-20"])):
        print("==", l, len(q), "| 매수가 기준 익절, 캔들끝", f"{(q['M캔들끝']>0).mean():.0%} {q['M캔들끝'].mean()*100:+.2f} ({q['rM캔들끝'].mean()*100:+.2f})")
        for n, _, _ in K: v = q["F" + n] * 100; dd = (v - q["rF" + n] * 100).groupby(q.day).mean(); print(f"   {n:8s} {(v>0).mean():.0%} {v.mean():+.2f} ({q['rF'+n].mean()*100:+.2f}) 익{v[v>0].mean():+.1f} 손{v[v<=0].mean():+.1f} 최악{v.min():+.1f} t{dd.mean()/dd.std()*len(dd)**.5:.1f} 상3빼{v.sort_values()[:-3].mean():+.2f}")
        s = q[q.t]; print(f"   손절선 닿음 {len(s)}/{len(q)} | 그 봉이 되돌아 끝남 {s.tb.mean():.0%} (아무 때 {q.rb.sum()/q.rn.sum():.0%}) | 나중에 익절 자리 {s.tl.mean():.0%} (아무 때 {q.rl.sum()/q.rn.sum():.0%}) | 봉 절반도 안 뚫고 익절까지 {s.tn.mean():.0%} (아무 때 {q.rnn.sum()/q.rn.sum():.0%})")
    r = y[(y.tk == "SOXL") & (y.iv == "10m") & (y.sig == pd.Timestamp("2025-03-12 08:30", tz="America/New_York"))]; print(r[["px", "zb", "atr", "tpM", "tpF"] + ["F" + n for n, _, _ in K]].round(4).T.to_string())
