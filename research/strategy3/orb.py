"""전략 3 찾기 3(12/28): 장 초반 돌파(그날 돈이 몰린 종목). 야후 60분봉 약 2.9년, 종목은 전날까지 20일 평균 거래대금 3억 달러 이상, 60일 하루 평균 움직임 3% 이상, 상장 250일 이상. 비용 0.2%. 아래는 전부 결과 보기 전에 정함.
[몰림] 첫 1시간(뉴욕 9:30~10:30) 거래량이 앞 20일 같은 시간 평균의 2배 이상.
[사는 때] 첫 1시간이 양봉이고, 그 뒤 첫 1시간 고가를 넘는 순간 그 가격에(시가가 이미 위면 시가). 그날 안에 안 넘으면 없음.
[손절] 첫 1시간 저가. 산 봉에서 저가를 건드렸으면 순서를 모르니 손절로 봄.
[파는 때] 가 = 그날 장 끝. 나 = 손절을 매일 전날 저가로 올리며 길어야 5거래일. 다 = 첫 봉 끝에 바로 사서(돌파 안 기다림) 그날 장 끝.
[합격] A·B 모두 한 번 +0.7% 이상(가·다) 또는 +1.5% 이상(나), 날짜로 묶은 t 2 이상, 3년 모두 플러스.
결과: 모두 불합격. 2배 -0.5~+0.1%, 3배도 A만 플러스."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy3"); from scan8 import *
def job2(a):
    s, d, z, rv = a; I = ind(d); f = pd.DataFrame({"dv": I["dv"], "mv": I["mv"], "n": np.arange(len(d))}, index=d.index).shift(1); mi = z.index.hour * 60 + z.index.minute; g = z[(mi >= 570) & (mi < 960) & (z.index.minute == 30)]; dy = g.index.normalize(); R = []; G = {k: v for k, v in g.groupby(dy) if len(v) >= 4 and v.index[0].hour == 9}; days = sorted(G); V = pd.Series({k: G[k].v.iloc[0] for k in days}); av = V.rolling(20).mean().shift(1); lo = {k: G[k].l.min() for k in days}
    for i, k in enumerate(days):
        if k < pd.Timestamp("2024-02-28") or k not in f.index: continue
        q = f.loc[k]
        if not (q.dv >= 3e8 and q.mv >= .03 and q.n >= 250): continue
        x = G[k]; o, h, l, c = (x[y].values for y in "ohlc"); hot = V[k] >= rv * av[k]; R.append((s, k, "아무", c[-1] / c[0] - 1 - FEE, 0))
        if not hot or c[0] <= o[0]: continue
        R.append((s, k, "다", c[-1] / c[0] - 1 - FEE, 0)); H, Lw = h[0], l[0]
        for j in range(1, len(x)):
            if h[j] > H:
                p = max(o[j], H); done = False
                for m in range(j, len(x)):
                    if l[m] <= Lw: r = min(o[m], Lw) / p - 1 - FEE if m > j else Lw / p - 1 - FEE; R += [(s, k, "가", r, 0), (s, k, "나", r, 0)]; done = True; break
                if done: break
                R.append((s, k, "가", c[-1] / p - 1 - FEE, 0)); st = max(Lw, lo[k]); r = None
                for n in range(1, 5):
                    if i + n >= len(days): break
                    y = G[days[i + n]]
                    if y.l.min() <= st: r = min(y.o.iloc[0], st) / p - 1 - FEE; break
                    st = max(st, lo[days[i + n]]); last = y.c.iloc[-1]
                    if n == 4: r = last / p - 1 - FEE
                if r is None: r = y.c.iloc[-1] / p - 1 - FEE
                R.append((s, k, "나", r, n)); break
    return R
if __name__ == "__main__":
    D = data(); Z = pd.read_pickle(f"{SP}/bb/h1.pkl"); Z.update(pd.read_pickle(f"{SP}/bb/fill.pkl")[0]); L = sorted(Z); A = set(L[::2]); t = lambda z: (lambda m: m.mean() / m.std() * len(m) ** .5)(z.groupby("d").r.mean())
    with Pool(4) as p:
        for rv in (2., 3.):
            X = pd.DataFrame([r for q in p.map(job2, [(s, D[s], Z[s], rv) for s in L], chunksize=8) for r in q], columns="s d k r n".split()); print(f"## 첫 시간 거래량 {rv:.0f}배")
            for k in ("아무", "가", "나", "다"):
                for g, z in (("A", X[(X.k == k) & X.s.isin(A)]), ("B", X[(X.k == k) & ~X.s.isin(A)])): w = z.r > 0; print(f"  {k} {g}: {len(z)}번 승 {w.mean():.0%} 평균 {z.r.mean():+.2%} (이길 때 {z.r[w].mean():+.1%} 질 때 {z.r[~w].mean():+.1%}) t {t(z):.1f} 해마다", {int(y): f"{v.mean():+.2%}({len(v)})" for y, v in z.groupby(z.d.dt.year).r})
