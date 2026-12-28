"""볼린저 평균회귀 4시간봉 2차(12/28): 더 많이 출렁이는 종목, 더 깊은 이탈이면 나은가. 결과 보기 전 정함: 고르기는 이름 순서 절반 A에서만(30번 이상인 칸 중 한 번 평균 1등), 채점은 B와 3배 상품 묶음. 합격 기준은 boll_rev.py 그대로(+3%, 하루당 1%, 주 t 2, 아무 때보다 나음, 해마다 플러스).
칸 = 60일 하루 평균 움직임(3·4·5·6·8% 이상) x 이탈 깊이(2·2.5·3 표준편차 이상) x 손절(없음·3 ATR·-20%) x 파는 곳(20봉 평균·상단).
결과: 2.5표준편차·움직임 4% 이상·평균에서 매도 칸이 A 248번 +3.4%, B 253번 +3.1%(손절 -20%면 둘 다 +2.8%). 3배 등 상품은 +0.07%로 안 됨. 90칸 중 고른 것이라 옛날 자료 시험이 필요 -> boll_old.py."""
from boll_4h import *
E3 = "TQQQ TECL SPXL UPRO TNA FAS LABU YINN KORU FNGU NVDL TSLL CONL MSTU MSTX BITX ETHU NUGT JNUG GDXU AGQ UCO BOIL DPST CURE DFEN NAIL DRN WEBL CWEB BULZ AMDL PLTU NVDX TSLR SQQQ SOXS SPXS TZA UVXY LABD YANG KOLD SCO ZSL DUST".split()
def one(a):
    s, d, z, grp = a; b = bars(z); f = prep(d, b); I = ind(b); o, h, l, c = (b[x].values for x in "ohlc"); n = len(c); sd = (I["up"] - I["mid"]) / 2; dep = (I["mid"] - c) / sd; base = (f.dv >= 3e8 if grp != "E" else f.dv >= 3e7).values & (f.n >= (250 if grp != "E" else 60)).values & (c >= 5) & (b.index.hour < 20); mv = f.mv.values; day = b.index.values; R = []
    for k in (2., 2.5, 3.):
        S = np.flatnonzero((dep >= k) & ~np.r_[False, dep[:-1] >= k] & base & (mv >= .03)); S = S[S >= 60]
        for st in (0, 3, 20):
            for ex in ("mid", "up"):
                last = -1; T = I[ex]
                for i in S:
                    if i <= last or i >= n - 1: continue
                    p = c[i]; lim = -1. if st == 0 else p * .8 if st == 20 else p - 3 * I["atr"][i]; x, w, j = c[-1], "보유", n - 1
                    for j in range(i + 1, n):
                        if l[j] <= lim: x = min(o[j], lim); w = "손절"; break
                        if c[j] >= T[j]: x = c[j]; w = "평균"; break
                    R.append((s, grp, k, st, ex, mv[i], day[i], day[j], x / p - 1 - FEE, w)); last = j
    g = np.random.default_rng(sum(map(ord, s))); q = np.flatnonzero(base & (mv >= .03) & (c < I["mid"])); q = q[q >= 60]
    for i in g.permutation(q)[:max(1, len(q) // 8)]:
        for j in range(i + 1, n):
            if c[j] >= I["mid"][j]: R.append((s, grp, 0., 0, "mid", mv[i], day[i], day[j], c[j] / c[i] - 1 - FEE, "평균")); break
    return R
if __name__ == "__main__":
    p3 = f"{SP}/bb/e3.pkl"
    if not os.path.exists(p3):
        H = {"User-Agent": "Mozilla/5.0"}
        def dd(s):
            j = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&range=5y", headers=H), timeout=20))["chart"]["result"][0]; q = j["indicators"]["quote"][0]; d = pd.DataFrame({a[0]: q[a] for a in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna(); return d[~d.index.duplicated(keep="last")]
        def both(s):
            try: d = dd(s); z = dl(s)[1]; return s, d, z
            except Exception: return s, None, None
        with TX(8) as p: pd.to_pickle({s: (d, z) for s, d, z in p.map(both, E3) if z is not None}, p3)
    D = load(); Z = pd.read_pickle(f"{SP}/bb/h1.pkl"); L = sorted(Z); A = set(L[::2]); Q = pd.read_pickle(p3)
    with Pool(4) as p: X = pd.DataFrame([r for q in p.map(one, [(s, D[s], Z[s], "A" if s in A else "B") for s in L] + [(s, *v, "E") for s, v in Q.items()], chunksize=6) for r in q], columns="s g k st ex mv d e r why".split())
    X["d"] = pd.to_datetime(X.d); X["e"] = pd.to_datetime(X.e); X["day"] = (X.e - X.d).dt.total_seconds() / 86400; X.to_pickle(f"{SP}/bb/X5.pkl"); print("3배 등 상품", len(Q), "거래", len(X)); C = []
    for k in (2., 2.5, 3.):
        for st in (0, 3, 20):
            for ex in ("mid", "up"):
                for m in (.03, .04, .05, .06, .08):
                    y = X[(X.k == k) & (X.st == st) & (X.ex == ex) & (X.mv >= m)]; C.append((k, st, ex, m, *[v for g in "ABE" for v in (lambda q: (len(q), q.r.mean() * 100, q.r.sum() / max(q.day.sum(), 1) * 100))(y[y.g == g])]))
    C = pd.DataFrame(C, columns="깊이 손절 파는곳 움직임 A수 A평균 A하루 B수 B평균 B하루 E수 E평균 E하루".split()).round(2); print("칸", len(C), "A와 B 평균의 상관", round(C[(C.A수 >= 30) & (C.B수 >= 30)][["A평균", "B평균"]].corr().iloc[0, 1], 2)); T = C[C.A수 >= 30].sort_values("A평균", ascending=False); print(T.head(8).to_string(index=False)); print("기본(2, 3ATR, mid):\n", C[(C.깊이 == 2) & (C.손절 == 3) & (C.파는곳 == "mid")].to_string(index=False)); print("손절 없음, mid:\n", C[(C.손절 == 0) & (C.파는곳 == "mid")].to_string(index=False)); print("하나도 안 고른 전체 칸 중간값", C[["A평균", "B평균", "E평균"]].median().to_dict())
    k, st, ex, m = T.iloc[0][["깊이", "손절", "파는곳", "움직임"]]; print("\nA 1등 칸:", k, st, ex, m)
    for g in "ABE": y = X[(X.k == k) & (X.st == st) & (X.ex == ex) & (X.mv >= m) & (X.g == g)]; b = X[(X.k == 0) & (X.mv >= m) & (X.g == g)]; print(" ", g, desc(y), {int(a): f"{v:+.1%}" for a, v in y.groupby(y.d.dt.year).r.mean().items()}, "| 아무 때", f"{b.r.mean():+.2%}")
