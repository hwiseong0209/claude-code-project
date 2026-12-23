"""손절 기준 바꾸기 (익절 = 매수가+FVG 2배 고정). 여유 = 봉 평균 크기(ATR20)의 b배 또는 오더블럭 높이의 b배 아래"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri5 as T3, part as Pt; F = .001
def w2(O, H, L, C, a, px, st, tp, sd, lim, hard=None, need=1):
    """종가 손절(need번 연속), hard = 비상 손절(닿으면)"""
    k = 0
    for j in range(a, min(len(C), a + lim)):
        adv, fav = (L[j], H[j]) if sd > 0 else (H[j], L[j])
        if hard is not None and sd * (adv - hard) <= 0: return sd * ((hard if j == a else (min(O[j], hard) if sd > 0 else max(O[j], hard))) / px - 1) - 2 * F
        if j > a and sd * (fav - tp) >= 0 and k < need: return sd * ((max(O[j], tp) if sd > 0 else min(O[j], tp)) / px - 1) - 2 * F
        k = k + 1 if sd * (C[j] - st) < 0 else 0
        if k >= need: return sd * (C[j] / px - 1) - 2 * F
    return sd * (C[j] / px - 1) - 2 * F
def re_(O, H, L, C, a, px, st, tp, sd, lim):
    """닿으면 손절. 그 봉 포함 3봉 안에 종가가 저점 안으로 돌아오면 그 종가에 다시 사고, 손절은 그 꼬리 끝(닿으면). 재진입 1번"""
    for j in range(a, min(len(C), a + lim)):
        adv, fav = (L[j], H[j]) if sd > 0 else (H[j], L[j])
        if sd * (adv - st) <= 0:
            r1 = sd * ((st if j == a else (min(O[j], st) if sd > 0 else max(O[j], st))) / px - 1) - 2 * F
            for q in range(j, min(j + 3, len(C) - 2)):
                if sd * (C[q] - st) > 0: ext = L[j:q+1].min() if sd > 0 else H[j:q+1].max(); return r1 + Pt.wk(O, H, L, C, q + 1, C[q], ext, tp, None, sd, lim, 0)
            return r1
        if j > a and sd * (fav - tp) >= 0: return sd * ((max(O[j], tp) if sd > 0 else min(O[j], tp)) / px - 1) - 2 * F
    return sd * (C[j] / px - 1) - 2 * F
B = [("지금(닿으면)", "a", 0)] + [(f"봉크기 {b}배 아래", "a", b) for b in (.1, .2, .3, .5, .75, 1., 1.5)] + [(f"오더블럭 {b}배 아래", "h", b) for b in (.25, .5, 1.)] + [("캔들 끝나고", "c", 0), ("캔들 끝나고+비상 1배", "e", 1.), ("캔들 끝나고+비상 2배", "e", 2.), ("캔들 2개 연속", "c2", 0), ("다시 사기", "r", 0)]
def go(k, b, O, H, L, C, a, px, zb, tp, at, h_, sd, lim):
    if k == "a": return Pt.wk(O, H, L, C, a, px, zb - sd * b * at, tp, None, sd, lim, 0)
    if k == "h": return Pt.wk(O, H, L, C, a, px, zb - sd * b * h_, tp, None, sd, lim, 0)
    if k == "c": return w2(O, H, L, C, a, px, zb, tp, sd, lim)
    if k == "e": return w2(O, H, L, C, a, px, zb, tp, sd, lim, zb - sd * b * at)
    if k == "c2": return w2(O, H, L, C, a, px, zb, tp, sd, lim, None, 2)
    return re_(O, H, L, C, a, px, zb, tp, sd, lim)
def job(z):
    D, q = z; O, H, L, C = (D[k].values for k in "ohlc"); up = C > pd.Series(C).rolling(200).mean().values; at = pd.Series(H - L).rolling(20).mean().values; rng = np.random.default_rng(5); out = []
    for r in q.itertuples():
        j, sd, lim = int(r.j), int(r.sd), Pt.LIM[r.iv]; px = min(O[j], r.et) if sd > 0 else max(O[j], r.et); f = abs(r.top - r.bot); tp = px + sd * 2 * f; h_ = abs(r.zt - r.zb); A = at[j-1]
        d = dict(tk=r.tk, sd=sd, j=j, d=r.d, day=r.day, iv=r.iv, sig=r.sig, idx=r.Index, atr=A / px, obh=h_ / px, dist=abs(px - r.zb) / A); w = np.arange(max(210, j - 1500), min(len(C) - lim - 2, j + 1500)); w = w[up[w] == (r.trend == (sd > 0))]; w = rng.choice(w, min(8, len(w)), replace=False) if len(w) else w
        # 손절에 닿은 자리: 그 봉 종가가 돌아왔나, 그 뒤 익절 자리까지 갔나
        S = next((q_ for q_ in range(j, min(len(C), j + lim)) if sd * ((L[q_] if sd > 0 else H[q_]) - r.zb) <= 0), None); T = next((q_ for q_ in range(j + 1, min(len(C), j + lim)) if sd * ((H[q_] if sd > 0 else L[q_]) - tp) >= 0), None)
        d["stopped"] = S is not None and (T is None or S <= T); d["back"] = d["stopped"] and sd * (C[S] - r.zb) > 0; d["laterTP"] = d["stopped"] and T is not None
        if d["laterTP"]: d["pierce"] = max(sd * (r.zb - (L[S:T+1] if sd > 0 else H[S:T+1]))) / A
        for n, k, b in B:
            d[n] = go(k, b, O, H, L, C, j, px, r.zb, tp, A, h_, sd, lim); z_ = [go(k, b, O * px / C[e], H * px / C[e], L * px / C[e], C * px / C[e], e + 1, px, r.zb, tp, A, h_, sd, lim) for e in w] if len(w) else []; d["r" + n] = np.mean(z_) if z_ else np.nan
        out.append(d)
    return pd.DataFrame(out)
def nolap(q):
    keep = []
    for g, z in q.sort_values("j").groupby(["tk", "iv", "sd"]):
        last = -1
        for ix, j, e in zip(z.index, z.j, z["e종가"]):
            if j > last: keep.append(ix); last = e
    return q.loc[keep]
def g(q, n): v = q[n].astype(float) * 100; d = (v - q["r" + n] * 100).groupby(q.day).mean(); s = v.sort_values(); return f"{(v>0).mean():.0%} {v.mean():+.2f} ({q['r'+n].mean()*100:+.2f}) 익{v[v>0].mean():+.1f} 손{v[v<=0].mean():+.1f} 최악{v.min():+.1f} t{d.mean()/d.std()*len(d)**.5:.1f} 상3빼{s[:-3].mean():+.2f}"
if __name__ == "__main__":
    from multiprocessing import Pool
    OLD = ["SOXL", "MU", "SNDK", "TQQQ", "QQQ", "NVDA", "AMD", "AVGO"]   # 새 종목은 확인용이라 안 봄
    x = pd.read_pickle(f"{SP}/day/les.pkl"); x = x[(x.cap == 1) & x.touch & x.tk.isin(OLD) & x.trend & (x.cnt >= 3)]; X = pd.read_pickle(f"{SP}/day/bars5.pkl"); J = [(X[(t, iv)] if iv in ("5m", "60mx") else T3.rs(X[(t, "5m")], iv[:-1] + "min"), q) for (t, iv), q in x.groupby(["tk", "iv"])]
    with Pool(4) as p: y = pd.concat(p.map(job, J, chunksize=1)).set_index("idx")
    y = y.join(x[["cnt", "trend", "strict", "fresh", "bosj", "e종가"]]); y.to_pickle(f"{SP}/day/stp.pkl")
    for l, q in (("확정 모양", y[y.strict]), ("붙기만 포함", y), ("속슬 확정", y[y.strict & (y.tk == "SOXL")])):
        q = nolap(q); s = q[q.stopped]; print("==", l, len(q), "| 손절선 닿음", len(s), "그 봉 종가 돌아옴", int(s.back.sum()), "나중에 익절 자리까지 감", int(s.laterTP.sum()), "그때 뚫은 깊이(봉크기 배) 중간", round(s[s.laterTP].pierce.median(), 2) if s.laterTP.any() else "-", "| 매수~손절 거리(봉크기 배) 중간", round(q.dist.median(), 2))
        for n, _, _ in B: print(f"   {n:14s}", g(q, n))
    q = y[(y.tk == "SOXL") & (y.sig == pd.Timestamp("2025-03-12 08:30", tz="America/New_York")) & (y.iv == "10m")]; print("4번", (q[[n for n, _, _ in B]] * 100).round(2).T.to_string())
