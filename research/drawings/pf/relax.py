import sys, numpy as np, pandas as pd; from multiprocessing import Pool; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/pf"); import eng; pd.set_option("display.width", 250)
DEV = pd.read_pickle(f"{SP}/pf/dev.pkl"); DEV.pop("VIX", None); NEW = pd.read_pickle(f"{SP}/pf/new.pkl"); PER = [("2000", "2013"), ("2013", "2024-12-22"), ("2024-12-22", "2030")]
def sim(a):
    """고른 조합 하나를 겹치지 않게(들고 있는 동안 새로 안 삼) 다시 계산"""
    t, D, key = a; sg, tr, e, s, x = key; nm, M, atr, m5 = eng.feats(D); m = M[nm.index((sg, tr))]; O, H, L, C = (D[k].values for k in "ohlc"); n = len(C); out = []; i = 200
    while i < n - 1:
        if not m[i] or not np.isfinite(atr[i]): i += 1; continue
        j = i + 1; P = C[i] if e == "종가" else O[j] if e == "다음시가" else (max(O[j], H[i]) if H[j] > H[i] else None) if e == "돌파" else (min(O[j], C[i] - float(e.split("-")[1]) * atr[i]) if L[j] <= C[i] - float(e.split("-")[1]) * atr[i] else None)
        S = None if P is None else L[i] - .02 * atr[i] if s == "봉저점" else P - float(s[:-3]) * atr[i]
        if P is None or not S < P * .9995: i += 1; continue
        T = P + float(x[0]) * (P - S) if x[-1] == "R" else None; mx = int(x[:-1]) if x[-1] == "봉" else 10; ts = S; r = None
        for k in range(1, mx + 1):
            b = i + k; en = k == 1 and e != "종가"
            if b >= n: break
            if L[b] <= ts: r = (ts if en else min(O[b], ts)) / P - 1; break
            if T and H[b] >= T and not (en and e[:3] == "지정가"): r = (T if en else max(O[b], T)) / P - 1; break
            if k == mx or (x == "5선위" and C[b] > m5[b]) or (x == "전봉고가위" and C[b] > H[b-1]): r = C[b] / P - 1; break
            if x == "전봉저점따라": ts = max(ts, L[b])
        if r is None: break
        out.append((t, D.index[i], D.index[b], k, 3 * r - .002, 3 * (P / S - 1))); i = b if e == "종가" else max(b, i + 1)
    return out
def g(a): r = a.r.values; w, l = r[r > 0], r[r <= 0]; return f"{len(r):4d}번 {len(w)/len(r):3.0%} {w.mean()/-l.mean():.2f}:1 {r.mean()*100:+.2f}%" if len(w) and len(l) else f"{len(r)}번"
if __name__ == "__main__":
    T = pd.read_pickle(f"{SP}/pf/day1_T.pkl"); T = T[(T.방향 == "롱") & (T.n0 >= 650) & (T.신호 != "아무때나")].copy(); T["비율"] = T.승0 * T.비0 / (1 - T.승0); K = []
    for l, z in (("가 손익비 2 이상", T[T.비0 >= 2]), ("나 승률 50% 초과", T[T.승0 > .5]), ("다 1.5 이상·45% 이상", T[(T.비0 >= 1.5) & (T.승0 >= .45)])): z = z.sort_values("비율", ascending=False); print(l, len(z)); print(z.head(4).drop(columns=["방향"]).round(2).to_string(index=False)); K.append((l, tuple(z.iloc[0][["신호", "추세", "진입", "손절", "청산"]])))
    K.append(("참고 3일 하락+추세위+종가+저점손절+10봉", ("3봉연속하락", "추세위", "종가", "봉저점", "10봉")))
    with Pool(4) as p:
        for l, k in K:
            b = ("아무때나",) + k[1:]; f = lambda U, k: pd.DataFrame(sum(p.map(sim, [(t, D[D.index >= "1999"], k) for t, D in U.items()]), []), columns=["t", "d", "e", "n", "r", "risk"]); a, c, ab, cb = f(DEV, k), f(NEW, k), f(DEV, b), f(NEW, b); a = a[a.d >= "2000"]; print("##", l, k, "보유", f"{a.n.mean():.1f}일", "손절폭(3배)", f"{a.risk.median()*100:.1f}%")
            for q, (u, v) in zip(("00~12", "13~24", "최근2년"), PER): z = a[(a.d >= u) & (a.d < v)]; y = ab[(ab.d >= u) & (ab.d < v)]; print("   ", q, g(z), "| 아무 날", g(y))
            print("    처음 보는 14개", g(c), "| 아무 날", g(cb), "| 플러스 종목", sum(z.r.mean() > 0 for _, z in c.groupby("t")), "/", c.t.nunique()); h = a[a.t.isin(["SOXX", "QQQ", "SPY"])]; print("    ", {t: g(z) for t, z in h.groupby("t")}); a.to_pickle(f"{SP}/pf/relax_{l[0]}.pkl")
