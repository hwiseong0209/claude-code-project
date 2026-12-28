"""12/28 사용자(유튜브 화면): "표준편차 2와 3을 동시에 깨면 그때 롱을 잡거나 숏을 잡는 것도 봐도 돼. 레버리지를 쓸 거면 무조건 본주 기준으로 봐".
주 규칙 = 4시간봉 20봉. 봉 저가가 2·3표준편차 하단을 모두 뚫고 종가는 3 안으로 돌아오면(꼬리) 봉 끝에 롱, 위쪽은 거울로 숏. 가운데 선에 닿거나 5일이면 정리, 손절 20%, 비용 0.2%. 꼬리는 정규장 값만(야후 장외 고가·저가는 잘못 찍힌 것이 많음).
비교 = 종가까지 2 안으로 돌아온 꼬리 / 뚫기만 하면 / 종가가 3 밖 / 닿는 순간 지정가. 이웃 = 2.75·3.25, 1시간봉(정규장).
주식 = 100억 달러↑·움직임 4%↑·거래대금 3억↑. 레버리지 = 본주 25개(지수·대형주)에서 신호를 보고 롱은 2·3배, 숏은 인버스를 삼(움직임 조건 없음).
합격(결과 보기 전): 롱·숏 따로. 30번 이상, 한 번 +2%(숏 +1%) 이상, 아무 때(가운데 선 아래/위에서 산 것)보다 +1%p 이상, 24~25·26 둘 다 플러스, 종목 절반 A·B 둘 다 플러스, 안 본 100억 미만도 플러스, 이웃 셋 모두 플러스.
결과: 롱·숏 모두 불합격. 4시간봉 3.0 꼬리 롱 +1.09%(262번 승 61%, 아무 때 +0.89%), 숏 -0.87%(299번 승 59%). 본주 신호로 레버리지: 롱 -0.25%(508번), 숏(인버스) -0.80%(409번). 1시간봉 롱 -0.31%, 숏 -0.79%."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from boll_vol2 import *; from major_cap import at; from boll_4h import prep
KIND = ["꼬리", "꼬리(2 안)", "뚫기만", "종가도 밖", "지정가"]
def clean(z, d=None):
    z = z.copy(); m = z.index.hour * 60 + z.index.minute; e = (m < 570) | (m >= 960); c = z.c.values.copy(); p, n = np.r_[c[0], c[:-1]], np.r_[c[1:], c[-1]]; bad = e & (abs(c / p - 1) > .08) & (abs(c / n - 1) > .08) & (abs(n / p - 1) < .04); z = z[~bad]; e = e[~bad]; o = np.where(e & (abs(z.o / z.c - 1) > .08), z.c, z.o); z["o"] = o; z["h"] = np.where(e, np.maximum(z.o, z.c), z.h); z["l"] = np.where(e, np.minimum(z.o, z.c), z.l)
    if d is not None:
        q = d.reindex(z.index.normalize()); k = ~e & (abs(z.c.values / q.c.values - 1) < .4); z["h"] = np.where(k, np.fmin(z.h.values, np.maximum(q.h.values, np.maximum(z.o, z.c))), z.h); z["l"] = np.where(k, np.fmax(z.l.values, np.minimum(q.l.values, np.minimum(z.o, z.c))), z.l)
    return z, e
def chart(z, d, H):
    z, e = clean(z, d)
    if H == 4: b = bars(z); return b, b.index + pd.Timedelta("4h")
    b = z[~e]; return b, b.index + pd.Timedelta("1h")
def sim(b, x, tend, i, side, p, first, mid):
    """b: 신호 차트, x: 실제 사고파는 상품(같은 시간축), first: 지정가면 산 봉의 저가도 확인"""
    c, o, l, h = x.c.values, x.o.values, x.l.values, x.h.values; bc = b.c.values; up = side > 0 or x is not b; lim = p * (.8 if up else 1.2); g = lambda y: (y / p - 1 if up else 1 - y / p) - FEE
    if first and x is b and (l[i] <= lim if up else h[i] >= lim): return g(lim), "손절", i
    for j in range(i + 1, len(c)):
        if up and l[j] <= lim: return g(min(o[j], lim)), "손절", j
        if not up and h[j] >= lim: return g(max(o[j], lim)), "손절", j
        if (bc[j] - mid[j]) * side >= 0: return g(c[j]), "평균", j
        if tend[j] - tend[i] >= pd.Timedelta("5D"): return g(c[j]), "기간", j
    return g(c[-1]), "보유", len(c) - 1
def job(a):
    s, d, z, H, K, lev, seed = a; b, te = chart(z, d, H); c = b.c; m, sd = c.rolling(20).mean().values, c.rolling(20).std(ddof=0).values; c, l, h = c.values, b.l.values, b.h.values; m1, s1 = pd.Series(c).rolling(19).mean().shift(1).values, pd.Series(c).rolling(19).std(ddof=0).shift(1).values; q = K * np.sqrt(.95 / (361 / 400 - K * K * 19 / 400)); R = []; g = np.random.default_rng(seed)
    if lev is None: f = prep(d, b); ok = ((f.dv >= 3e8) & (f.mv >= .04) & (f.n >= 250)).values & (c >= 5)
    else: ok = np.ones(len(c), bool)
    ok[:60] = False; ok[-1] = False
    for side in (1, -1):
        e = l if side > 0 else h; B2, B3 = m - side * 2 * sd, m - side * K * sd; pierce = ((e - B3) * side < 0); ins3 = (c - B3) * side >= 0; ins2 = (c - B2) * side >= 0; T = m1 - side * q * s1; touch = (e - T) * side <= 0
        S = dict(zip(KIND, (pierce & ins3, pierce & ins2, pierce, ~ins3, touch))); rnd = (c - m) * side < 0; X = b
        if lev is not None:
            y = lev[side]
            if y is None: continue
            y, _ = clean(*y); y = bars(y) if H == 4 else y[~((y.index.hour * 60 + y.index.minute < 570) | (y.index.hour >= 16))]; X = y.reindex(b.index); cc = X.c.ffill(); X = pd.DataFrame({k: X[k].fillna(cc) for k in "ohlc"}, index=b.index)
        for n, u in S.items():
            i = 60; v = np.flatnonzero(u & ok); last = -1
            if lev is not None and n == "지정가": continue
            for i in v:
                if i <= last: continue
                p = c[i] if X is b else X.c.values[i]
                if n == "지정가": p = min(T[i], b.o.values[i]) if side > 0 else max(T[i], b.o.values[i])
                if not np.isfinite(p): continue
                r, w, j = sim(b, X, te, i, side, p, n == "지정가", m); last = j; R.append((s, side, n, te[i], te[j], r, w))
        for i in g.permutation(np.flatnonzero(rnd & ok))[:60]:
            p = X.c.values[i]
            if np.isfinite(p): r, w, j = sim(b, X, te, i, side, p, False, m); R.append((s, side, "아무 때", te[i], te[j], r, w))
    return pd.DataFrame(R, columns="s side k d e r w".split())
f = lambda x: f"{x.r.mean():+.2%}({len(x)}, 승{(x.r > 0).mean():.0%})" if len(x) else "없음"
if __name__ == "__main__":
    D, Z, _ = full(); PS, O = pd.read_pickle(f"{SP}/bb/pairs.pkl"); half = set(sorted(Z)[::2]); P = pd.read_pickle(f"{SP}/bb/capall.pkl"); P.update({k: v for k, v in pd.read_pickle(f"{SP}/bb/cap.pkl")[1].items() if v is not None}); G = lambda s: (O[(s, "h")], O[(s, "d")]) if (s, "h") in O else None; Q = {}
    with Pool(4) as pool:
        for H, K in ((4, 3.), (4, 2.75), (4, 3.25), (1, 3.)):
            A = pd.concat(pool.map(job, [(s, D[s], Z[s], H, K, None, n) for n, s in enumerate(Z)], chunksize=8)); A["cap"] = [at(s, t, P, D) for s, t in zip(A.s, A.d)]; L = pd.concat(pool.map(job, [(s, O[(s, "d")], O[(s, "h")], H, K, {1: G(v[0]), -1: G(v[1])}, n) for n, (s, v) in enumerate(PS.items())])); [x.__setitem__("d", pd.to_datetime(x.d)) or x.__setitem__("e", pd.to_datetime(x.e)) or x.__setitem__("r", x.r.astype(float)) for x in (A, L)]; Q[H, K] = (A, L)
            for side, nm in ((1, "롱"), (-1, "숏")):
                X = A[(A.side == side) & (A.cap >= 1e10)]; y = X[X.k == "꼬리"]; S = A[(A.side == side) & (A.cap < 1e10) & (A.k == "꼬리")]; print(f"\n## {H}시간봉 {K} {nm} 주식 100억↑ 꼬리 {f(y)} 손절 {(y.w == '손절').sum()} | 24~25 {f(y[y.d < '2026'])} 26 {f(y[y.d >= '2026'])} | A {f(y[y.s.isin(half)])} B {f(y[~y.s.isin(half)])} | 100억 미만 {f(S)}\n   ", " | ".join(f"{k} {f(X[X.k == k])}" for k in KIND[1:] + ["아무 때"]))
                W = L[L.side == side]; print("   본주 신호 → 레버리지:", " | ".join(f"{k} {f(W[W.k == k])}" for k in [*KIND[:4], "아무 때"]), "| 꼬리 24~25", f(W[(W.k == "꼬리") & (W.d < "2026")]), "26", f(W[(W.k == "꼬리") & (W.d >= "2026")]))
    pd.to_pickle(Q, f"{SP}/bb/double.pkl")
