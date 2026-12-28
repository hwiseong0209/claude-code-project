"""볼린저 평균회귀 옛날 자료 시험(12/28). 4시간봉은 2024년부터뿐이라, 하루에 두 점(시가·종가)으로 5일 밴드(10점)를 만들어 흉내 냄. 흉내의 이탈 깊이는 2024~2026에서 4시간봉 규칙과 거래 수가 비슷해지는 값으로만 맞춤(성적은 안 봄). 나머지(평균 닿으면 매도, 손절 -20%, 5일 지나면 매도, 움직임 4%, 3억 달러)는 그대로.
합격(결과 보기 전): 2010~2023 한 번 평균 플러스, 주 t 2 이상, 14년 중 9년 이상 플러스, 같은 조건 아무 날보다 나음.
결과: 불합격. 흉내 규칙은 2024~2026에서 4시간봉 거래의 75%와 겹치고 +2.40%인데, 2010~2023은 434번 -0.96%(2020 +1.4%, 2021 -2.7%, 2022 -1.9%, 2023 -1.0%). 이웃 깊이도 전부 마이너스 -> 전략 2로 쓰지 않음."""
from boll_rev import *
def tr(a):
    s, d, Ks, cap, m = a; I = ind(d); o, l, c = d.o.values, d.l.values, d.c.values; n = len(c); q = np.empty(2 * n); q[::2] = o; q[1::2] = c; Q = pd.Series(q); M = Q.rolling(10).mean().values; sd = Q.rolling(10).std(ddof=0).values; z = (M - q) / np.where(sd > 0, sd, np.nan); f = np.repeat(np.r_[np.nan, I["mv"][:-1]], 2); v = np.repeat(np.r_[np.nan, I["dv"][:-1]], 2); base = (f >= m) & (v >= 3e8) & (q >= 5); day = d.index.values; R = []; g = np.random.default_rng(sum(map(ord, s)))
    for K in Ks:
        hit = z >= K if K else np.zeros(2 * n, bool); S = np.flatnonzero(hit & ~np.r_[False, hit[:-1]] & base) if K else np.flatnonzero(base & (q < M)); S = S if K else np.sort(g.permutation(S)[:max(1, len(S) // 8)]) if len(S) else S; last = -1
        for i in S[S >= 500]:
            if i <= last or i >= 2 * n - 2: continue
            p = q[i]; lim = p * .8; x, w, j = q[-1], "보유", 2 * n - 1; d0 = day[i // 2]
            for j in range(i + 1, 2 * n):
                t = j // 2
                if j % 2 == 0 and q[j] <= lim: x = q[j]; w = "손절"; break
                if j % 2 == 1 and l[t] <= lim: x = lim; w = "손절"; break
                if q[j] >= M[j]: x = q[j]; w = "평균"; break
                if cap and (day[t] - d0) / np.timedelta64(1, "D") >= cap: x = q[j]; w = "기간"; break
            R.append((s, K, "", d0, day[j // 2], x / p - 1 - FEE, w, j - i)); last = j
    return R
if __name__ == "__main__":
    D = load(); Ks = (0, 1.8, 1.9, 2., 2.1, 2.2, 2.3)
    with Pool(3) as p: X = frame(p.map(tr, [(s, D[s], Ks, 5, .04) for s in D], chunksize=20))
    N = {K: int(((X.ent == K) & (X.d >= "2024-02-01")).sum()) for K in Ks}; print("2024~2026 거래 수", N); K = min(Ks[1:], key=lambda k: abs(N[k] - 532)); print("고른 흉내 깊이", K); X.to_pickle(f"{SP}/bb/old.pkl"); C = pd.read_pickle(f"{SP}/bb/C5.pkl")
    x, b = X[X.ent == K], X[X.ent == 0]; a = x[x.d >= "2024-02-01"]; w1, w2 = a.groupby(a.d.dt.to_period("W")).r.mean(), C.groupby(C.d.dt.to_period("W")).r.mean(); print("흉내 확인: 주 평균 수익 상관", round(pd.concat([w1, w2], axis=1).dropna().corr().iloc[0, 1], 2)); u = a[["s", "d"]].merge(C.assign(d2=C.d.dt.normalize())[["s", "d2"]], on="s"); print("  4시간봉 거래와 같은 종목·3일 안", f"{(u.assign(k=(u.d - u.d2).abs().dt.days <= 3).groupby(['s', 'd']).k.any()).mean():.0%}")
    for n, lo, hi in (("2024~2026 흉내", "2024-02-01", "2030"), ("2022~2023(안 봄)", "2022", "2024"), ("2010~2021(안 봄)", "2010", "2022"), ("2010~2023(안 봄)", "2010", "2024")): z = x[(x.d >= lo) & (x.d < hi)]; y = b[(b.d >= lo) & (b.d < hi)]; print(f"{n}: {desc(z)} | 아무 때 {y.r.mean():+.2%}")
    z = x[x.d < "2024"]; print("해마다", {int(k): f"{v.mean():+.1%}({len(v)})" for k, v in z.groupby(z.d.dt.year).r}); print("이웃 깊이 2010~2023", {k: f"{X[(X.ent == k) & (X.d < '2024')].r.mean():+.2%}({((X.ent == k) & (X.d < '2024')).sum()})" for k in Ks})
