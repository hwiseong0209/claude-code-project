"""전략 3 후보(12/28): 한 달(20거래일) 동안 30% 이상 빠진 종목 사기. features.py에서 고르기·확인 양쪽에 통한 유일한 특징이라 규칙으로 만들어 검사. 종목 조건은 scan8.py와 같음(거래대금 3억, 움직임 3%, 상장 250일, 5달러).
[규칙] 종가가 20거래일 전보다 30% 이상 낮으면 다음 날 시가에 매수. 5거래일째 종가에 매도, 손절 -20%(장중). 들고 있지 않으면 조건에 있는 동안 다시 살 수 있음. 비용 0.2%.
[검사, 결과 보기 전] (1) 최근 3년 한 번 +2% 이상, 주 t 2 이상, 3년 모두 플러스 (2) 이웃(기간 10~40일 x 하락 20~40%) 30칸 중 70% 이상이 플러스이고 아무 날보다 나음 (3) 이 특징을 고를 때 안 쓴 2022~2023년도 플러스 (4) 41개 레버리지 상품에서도 플러스.
결과: 거래만 보면 합격(730번 +2.75%, 주 t 3.4, 이웃 30칸 모두 플러스, 2022~23 +1.35%, 레버리지 +0.83%). 그러나 신호가 폭락일에 몰려 있어 통장에서는 불합격 -> alt3.py."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy3"); from scan8 import *
def run(d, S, mx=5, st=.2):
    o, h, l, c = (d[x].values for x in "ohlc"); n = len(c); R = []; last = -1; t = d.index.values
    for i in S:
        a = i + 1
        if a <= last or a >= n: continue
        p = o[a]; lim = p * (1 - st) if st else -1.; e = min(a + mx - 1, n - 1); x, w, j = c[e], "기간", e
        k = np.flatnonzero(l[a:e + 1] <= lim)
        if len(k): j = a + k[0]; x, w = (min(o[j], lim) if j > a else lim), "손절"
        R.append((t[i], t[a], t[j], x / p - 1 - FEE, w, 0.)); last = j
    return R
def cond(d, lo="2021-12-24", stock=True): I = ind(d); return ((I["dv"] >= (3e8 if stock else 5e7)) & (I["mv"] >= .03) & (d.c.values >= 5) & (np.arange(len(d)) >= 250) & (d.index >= lo))
def grid(a):
    s, d = a; ok = cond(d) if len(d) > 260 else np.zeros(1, bool); R = []
    if not ok.any(): return R
    for n in (10, 15, 20, 25, 30, 40):
        g = (d.c / d.c.shift(n) - 1).values
        for k in (20, 25, 30, 35, 40): R += [(s, (n, k), *r) for r in run(d, np.flatnonzero(ok & (g <= -k / 100)))]
    g = (d.c / d.c.shift(20) - 1).values; S = np.flatnonzero(ok & (g <= -.3)); R += [(s, f"손절 {int(z * 100)}%", *r) for z in (0, .1, .15) for r in run(d, S, 5, z)] + [(s, f"{m}일 보유", *r) for m in (2, 3, 4, 7, 10) for r in run(d, S, m)]
    for f in range(5): R += [(s, "아무", *r) for r in run(d, np.flatnonzero(ok)[f::5])]
    return R
if __name__ == "__main__":
    D = data(); L = sorted(D)
    with Pool(4) as p: X = fr(p.map(grid, [(s, D[s]) for s in L], chunksize=20))
    X.to_pickle(f"{SP}/bb/drop.pkl"); now, mid = X[X.d >= CUT], X[X.d < CUT]; yy = lambda z: {int(a): f"{b.mean():+.1%}({len(b)})" for a, b in z.groupby(z.d.dt.year).r}
    m = X[X.k == (20, 30)] if False else X[[k == (20, 30) for k in X.k]]; print("규칙 최근 3년", desc(m[m.d >= CUT]), "\n   ", yy(m)); print("규칙 2022~2023", desc(m[m.d < CUT])); b = X[X.k == "아무"]; print("아무 날 최근 3년", desc(b[b.d >= CUT]), "| 2022~2023", f"{b[b.d < CUT].r.mean():+.2%}")
    G = now[[isinstance(k, tuple) for k in now.k]]; H = mid[[isinstance(k, tuple) for k in mid.k]]; base = b[b.d >= CUT].r.mean()
    for n in (10, 15, 20, 25, 30, 40): print(f"  {n}일:", " ".join(f"-{k}% {z.r.mean():+.1%}({len(z)}, t{wk(z):.1f}; 22~23 {y.r.mean():+.1%})" for k in (20, 25, 30, 35, 40) for z, y in [(G[G.k == (n, k)], H[H.k == (n, k)])]))
    v = G.groupby("k").r.mean(); print("플러스이고 아무 날보다 나은 칸", f"{((v > 0) & (v > base)).mean():.0%}")
    for k in ("손절 0%", "손절 10%", "손절 15%", "2일 보유", "3일 보유", "4일 보유", "7일 보유", "10일 보유"): print(" ", k, desc(now[now.k == k]))
    E = pd.read_pickle(f"{SP}/bb/e3.pkl"); R = []
    for s, z in E.items():
        z = z[0] if isinstance(z, tuple) else z
        if z is None or len(z) < 260 or not {"o", "c", "v"} <= set(z.columns): continue
        z = z if z.index.normalize().duplicated().sum() == 0 else z.groupby(z.index.normalize()).agg(dict(o="first", h="max", l="min", c="last", v="sum")); ok = cond(z, "2023-12-26", False); R += [(s, "E", *r) for r in run(z, np.flatnonzero(ok & ((z.c / z.c.shift(20) - 1).values <= -.3)))]
    e = fr([R]); print("레버리지 상품", desc(e), yy(e))
