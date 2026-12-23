import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/sig"); import ref as RF
V = pd.read_pickle(f"{SP}/v22/exec2000_D_RSI.pkl"); J = pd.read_pickle(f"{SP}/sig/J.pkl"); b, E, T = RF.ref(J)
def ep(V):
    d = np.where(V.hp > 0, -1, np.where((V.ht > 0) | (V.hs > 0), 1, 0)); O = []; i = 0; e = V["eq"].values; n = len(d)
    while i < n:
        if d[i] == 0: i += 1; continue
        j = i
        while j + 1 < n and d[j + 1] == d[i]: j += 1
        x = min(j + 1, n - 1); O.append((V.index[i], V.index[x], d[i], e[x] / e[i] - 1, x - i)); i = j + 1
    return pd.DataFrame(O, columns="d e sd r days".split())
def tr(r): r = np.asarray(r); g, l = r[r > 0].mean(), -r[r <= 0].mean(); return f"{len(r)}번 승 {(r > 0).mean():.0%} 손익비 {g / l:.2f} 본전 {1 / (1 + g / l):.0%} 이길때 {g:+.1%} 질때 {-l:+.1%} 평균 {r.mean():+.1%} 큰 이익 3번 빼면 {np.sort(r)[:-3].mean():+.1%}"
def st(e): y = (e.index[-1] - e.index[0]).days / 365.25; q = e.pct_change().dropna(); return f"연 {(e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1:+.1%} 낙폭 {(e / e.cummax() - 1).min():.0%} 총 {e.iloc[-1] / e.iloc[0] - 1:+.0%} 샤프 {q.mean() / q.std() * 252 ** .5:.2f}"
P = ep(V); print("v22 거래(방향 바뀔 때까지 한 번) 2000~", tr(P.r)); [print("   ", l, tr(P.r[m]), "보유 중앙", int(P.days[m].median()), "일") for l, m in (("롱", P.sd > 0), ("숏", P.sd < 0), ("2010~", P.d >= "2010"), ("최근 2년", P.d >= "2024-12-01"))]
# RSI 규칙 하루별(뉴욕 16시 값)
px = J.c[(J.index.hour < 16)].groupby(J.index[J.index.hour < 16].date).last(); px.index = pd.to_datetime(px.index); days = V.index[(V.index >= "2024-12-02")]; ev = []
pos = []; cash = 1.; q = [(d + pd.Timedelta(hours=4), w, x) for d, w, x in E]; eq = {}; frac = 1.; k = 0; tot = 1.; P_ = []; base = 1.
for D in px.index[(px.index >= "2024-12-02")]:
    t = D + pd.Timedelta(hours=16)
    while k < len(q) and q[k][0] <= t:
        _, w, x = q[k]; k += 1
        if w == "1차": base = tot; P_ = [x]
        elif w == "추매": P_.append(x)
        else: tot = base * (1 + sum(.5 * (x / p - 1 - .002) for p in P_)); P_ = []
    eq[D] = tot if not P_ else base * (1 + sum(.5 * (px[D] / p - 1) for p in P_))
R = pd.Series(eq); R = R[~R.index.duplicated()]; F = pd.DataFrame({"v": V["eq"], "r": R}).dropna(); print("\n같은 기간", F.index[0].date(), "~", F.index[-1].date()); print("v22 ", st(F.v)); print("RSI 100%", st(F.r)); rr = F.pct_change().fillna(0); print("SOXL 보유", st(px.reindex(F.index).dropna())); print("일별 상관", round(rr.corr().iloc[0, 1], 2)); print("전체 v22 2000~", st(V["eq"]), "| 2010~", st(V["eq"][V.index >= "2010"])); print("RSI 거래", tr(T.r), "| 들고 있는 시간", f"{((T.e - T.d).dt.total_seconds().sum() / 86400) / (T.e.max() - T.d.min()).days:.0%}")
for w in (0, .1, .2, .3, .5): m = (1 + (1 - w) * rr.v + w * rr.r).cumprod(); print(f"v22 {1 - w:.0%} + RSI {w:.0%}", st(m), "| 그만큼 현금", st((1 + (1 - w) * rr.v).cumprod()))
y = V["eq"].resample("YE").last().pct_change(); y.iloc[0] = V["eq"][V.index < "2001"].iloc[-1] / V["eq"].iloc[0] - 1; print("v22 마이너스 해", {k.year: f"{v:+.0%}" for k, v in y.items() if v < 0}, len(y)); h = lambda a, z: (F.v[(F.index >= a) & (F.index < z)], F.r[(F.index >= a) & (F.index < z)])
for a, z in (("2024-12", "2025-06"), ("2025-06", "2025-12"), ("2025-12", "2026-06"), ("2026-06", "2026-12")): v, r = h(a, z); print(a, z, f"v22 {v.iloc[-1] / v.iloc[0] - 1:+.0%} RSI {r.iloc[-1] / r.iloc[0] - 1:+.0%}")
