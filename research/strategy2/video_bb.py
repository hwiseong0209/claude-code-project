"""12/28 사용자: 볼린저 유튜브 대본(12분 52초)을 학습해 보라. 대본의 매매법 셋 중 (1) 3표준편차 이탈은 boll_double.py에서 시험. 여기서는 (2)(3)을 대본 그대로.
(2) 스퀴즈: 가운데 선이 평평(10봉 변화 1표준편차 안)하고 밴드 폭이 최근 120봉의 아래 25%일 때, 종가가 2표준편차 밴드와 앞 20봉 고점(지지·저항)을 같이 넘으면 그 방향. 손절 = 그때 가운데 선.
(3) 추세선: 1번 = 상단에 닿은 가장 높은 봉, 2번 = 그 뒤 하단에 닿은 가장 낮은 봉, 3번 = 그 뒤 가운데 선에 닿고 아래에서 끝난 봉. 1-3번 고점을 이은 선을 종가가 넘으면 롱. 손절 = 2번 뒤 최저점. 숏은 거울. 상단에 다시 닿으면 처음부터, 3번 뒤 하단에 또 닿으면 2번부터 다시.
둘 다 손절폭 2배에서 절반 팔고 손절을 본전으로, 나머지는 종가가 가운데 선 아래면 팖. 한 봉에서 손절·익절이 겹치면 손절로 침. 비용 주식 0.2%, 코인 0.08%.
합격(결과 보기 전): 롱·숏 따로 4시간봉 100억 달러↑ 주식에서 30번 이상, 한 번 +2%(숏 +1%) 이상, 같은 손절폭으로 아무 때 산 것보다 +1%p 이상, 24~25·26 둘 다, 종목 절반 A·B 둘 다, 안 본 100억 미만, 1시간봉이 모두 플러스.
결과: 넷 모두 불합격. 주식 4시간봉 스퀴즈 롱 -0.76%(186번 승 32%) 숏 -1.97%(157), 추세선 롱 -1.30%(289 승 30%) 숏 -0.04%(309). 지지·저항을 같이 봐도 밴드만(+0.03%)보다 낫지 않음. 본주 신호→레버리지 롱 스퀴즈 +2.66%(228), 추세선 +2.95%(323)는 video_bb2.py에서 확인. 비트코인·이더 4시간봉 추세선 롱 +1.92%(235)지만 2025 -1.2%, 2026 -2.0%. 종가가 2표준편차 안에 있는 비율은 95%가 아니라 89%(3은 99.4%)."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from boll_double import *
def flip(b): return pd.DataFrame({"o": -b.o, "h": -b.l, "l": -b.h, "c": -b.c}, index=b.index)
def prepb(b):
    c = b.c; m = c.rolling(20).mean(); s = c.rolling(20).std(ddof=0); w = s / abs(m); return dict(o=b.o.values, h=b.h.values, l=b.l.values, c=c.values, m=m.values, s=s.values, sq=((w <= w.rolling(120).quantile(QT)) & (abs(m - m.shift(10)) <= s)).shift(1).fillna(False).values.astype(bool), top=b.h.rolling(BOX).max().shift(1).values)
QT, BOX = .25, 20
def squeeze(a, strict=True): u = a["sq"] & (a["c"] > a["m"] + 2 * a["s"]) & ((a["c"] > a["top"]) if strict else True); return [(i, a["m"][i]) for i in np.flatnonzero(u)]
def trend(a, lim=120):
    h, l, c, m, s = (a[k] for k in "hlcms"); st = 0; R = []; i1 = i2 = i3 = 0
    for i in range(25, len(c)):
        if st == 3 and c[i] > h[i1] + (h[i3] - h[i1]) * (i - i1) / (i3 - i1): R.append((i, l[i2:i + 1].min())); st = 0
        up, dn = h[i] >= m[i] + 2 * s[i], l[i] <= m[i] - 2 * s[i]
        if up and not dn: i1 = i if st != 1 or h[i] >= h[i1] else i1; st = 1; continue
        if st and i - i1 > lim: st = 0
        if st and dn: i2 = i if st in (1, 3) or l[i] <= l[i2] else i2; st = 2; continue
        if st == 2 and h[i] >= m[i] and c[i] < m[i] and h[i] < h[i1]: i3 = i; st = 3
        elif st == 3 and c[i] < m[i] and h[i] > h[i1] + (h[i3] - h[i1]) * (i - i1) / (i3 - i1) and h[i] < h[i1]: i3 = i
    return R
def play(a, i, stop, fee, te, cap=None, lev=None):
    """거울로 뒤집은 값도 그대로 됨. lev = (레버리지 종가, 배수, 부호)면 본주 가격으로 정한 시점의 레버리지 값으로 셈"""
    o, h, l, c, m = (a[k] for k in "ohlcm"); p = c[i]; R = p - stop; tp = p + 2 * R; half = False; got = 0.; q = abs(p); N = len(c)
    def val(y, j):
        if lev is None: return (y - p) / q
        L, k = lev; e = L[j] if y == c[j] else L[j - 1] * (1 + k * (y - c[j - 1]) / abs(c[j - 1])); return e / L[i] - 1
    for j in range(i + 1, N):
        if l[j] <= stop: x = val(min(o[j], stop), j); return (got + (.5 if half else 1) * x - fee), "본전" if half else "손절", j
        if not half and h[j] >= tp: got = .5 * val(max(o[j], tp), j); half = True; stop = p
        elif half and c[j] < m[j]: return got + .5 * val(c[j], j) - fee, "익절", j
        if cap and te[j] - te[i] >= cap: return got + (.5 if half else 1) * val(c[j], j) - fee, "기간", j
    return got + (.5 if half else 1) * val(c[-1], N - 1) - fee, "보유", N - 1
def job2(z):
    s, d, h, H, mode, lv, seed = z; g = np.random.default_rng(seed); O = []
    if mode == "코인": b = h if H == 1 else h.groupby(h.index.floor(f"{H}h")).agg({"o": "first", "h": "max", "l": "min", "c": "last"}); te = b.index + pd.Timedelta(f"{H}h"); ok = np.ones(len(b), bool); fee = .0008
    else: b, te = chart(h, d, H); fee = FEE
    if mode == "주식": f = prep(d, b); ok = ((f.dv >= 3e8) & (f.mv >= .04) & (f.n >= 250)).values & (b.c.values >= 5)
    if mode == "레버리지": ok = np.ones(len(b), bool)
    ok[:150] = False; ok[-1] = False
    for side in (1, -1):
        a = prepb(b if side > 0 else flip(b)); lev = None
        if mode == "레버리지":
            y, _ = clean(*lv[side]); L = (y.c.groupby(y.index.floor("4h")).last() if H == 4 else y.c).reindex(b.index).ffill(); r = pd.concat([b.c.pct_change(), L.pct_change()], axis=1).dropna(); r = r[r.iloc[:, 0].abs() > .004]; k = (r.iloc[:, 1] / r.iloc[:, 0]).median() * side; lev = (L.values, k)
        for n, sg in (("스퀴즈", squeeze(a)), ("밴드만", squeeze(a, False)), ("추세선", trend(a))):
            last = -1; w = []
            for i, stop in sg:
                if i <= last or not ok[i] or a["c"][i] - stop < .002 * abs(a["c"][i]) or (lev and not np.isfinite(lev[0][i])): continue
                r, y, j = play(a, i, stop, fee, te, None, lev); last = j; w.append((a["c"][i] - stop) / abs(a["c"][i])); O.append((s, side, n, te[i], te[j], r, y, w[-1])); O.append((s, side, n + " 5일", te[i], te[i], play(a, i, stop, fee, te, pd.Timedelta("5D"), lev)[0], "", w[-1]))
            v = np.flatnonzero(ok & ((np.isfinite(lev[0])) if lev else True))
            for u in w:
                for i in g.choice(v, 3) if len(v) else []: r, y, j = play(a, i, a["c"][i] - u * abs(a["c"][i]), fee, te, None, lev); O.append((s, side, n + " 아무 때", te[i], te[j], r, y, u))
    q = (abs(b.c - b.c.rolling(20).mean()) / b.c.rolling(20).std(ddof=0))[ok]; return pd.DataFrame(O, columns="s side k d e r w R".split()), (len(q), int((q <= 2).sum()), int((q <= 3).sum()))
def fr(x): p, n = x.r[x.r > 0], x.r[x.r <= 0]; return f"{x.r.mean():+.2%}({len(x)}, 승{(x.r > 0).mean():.0%}, 손익비 {p.mean() / -n.mean() if len(n) and len(p) else 0:.1f})" if len(x) else "없음"
def run(pool, L): o = pool.map(job2, L, chunksize=4); X = pd.concat([x for x, _ in o if len(x)]); X["d"] = pd.to_datetime(X.d); X["e"] = pd.to_datetime(X.e); X["r"] = X.r.astype(float); return X.reset_index(drop=True), np.array([y for _, y in o]).sum(0)
if __name__ == "__main__":
    M = sys.argv[2]; half = None
    with Pool(2) as pool:
        if M == "주식":
            D, Z, _ = full(); P = pd.read_pickle(f"{SP}/bb/capall.pkl"); P.update({k: v for k, v in pd.read_pickle(f"{SP}/bb/cap.pkl")[1].items() if v is not None}); half = set(sorted(Z)[::2])
            for H in (4, 1):
                X, q = run(pool, [(s, D[s], Z[s], H, M, None, n) for n, s in enumerate(Z)]); X["cap"] = [at(s, t, P, D) for s, t in zip(X.s, X.d)]; X.to_pickle(f"{SP}/bb/video{H}.pkl"); print(f"\n### 주식 {H}시간봉 | 종가가 2 안 {q[1] / q[0]:.1%} 3 안 {q[2] / q[0]:.2%}")
                for side, nm in ((1, "롱"), (-1, "숏")):
                    for n in ("스퀴즈", "밴드만", "추세선"): y = X[(X.side == side) & (X.k == n)]; S = y[y.cap < 1e10]; y = y[y.cap >= 1e10]; o = X[(X.side == side) & (X.cap >= 1e10)]; h = (y.e - y.d).dt.total_seconds() / 86400; print(f"{nm} {n}: {fr(y)} 손절폭 {y.R.median():.1%} 보유 {h.median():.1f}일 | 5일 제한 {fr(o[o.k == n + ' 5일'])} | 아무 때 {fr(o[o.k == n + ' 아무 때'])} | 24~25 {fr(y[y.d < '2026'])} 26 {fr(y[y.d >= '2026'])} | A {y.r[y.s.isin(half)].mean():+.2%} B {y.r[~y.s.isin(half)].mean():+.2%} | 100억 미만 {fr(S)}")
        else:
            PS, O = pd.read_pickle(f"{SP}/bb/pairs.pkl"); K = pd.read_pickle(f"{SP}/coin/b1h.pkl") if M == "코인" else {}; G = lambda s: (O[(s, "h")], O[(s, "d")])
            for H in (4, 1):
                X, q = run(pool, [(s, None, K[s], H, M, None, n) for n, s in enumerate(K)] if K else [(s, O[(s, "d")], O[(s, "h")], H, M, {1: G(v[0]), -1: G(v[1])}, n) for n, (s, v) in enumerate(PS.items())]); print(f"\n### {M} {H}시간봉 | 종가가 2 안 {q[1] / q[0]:.1%} 3 안 {q[2] / q[0]:.2%}"); X.to_pickle(f"{SP}/bb/video_{'c' if K else 'l'}{H}.pkl")
                for side, nm in ((1, "롱"), (-1, "숏")):
                    for n in ("스퀴즈", "추세선"): y = X[(X.side == side) & (X.k == n)]; print(f"{nm} {n}: {fr(y)} 5일 제한 {fr(X[(X.side == side) & (X.k == n + ' 5일')])} | 아무 때 {fr(X[(X.side == side) & (X.k == n + ' 아무 때')])} |", " ".join(f"{t}년 {v.mean():+.2%}({len(v)})" for t, v in y.groupby(y.d.dt.year).r), "| 속스" if not K else "", fr(y[y.s == "SOXX"]) if not K else "")
