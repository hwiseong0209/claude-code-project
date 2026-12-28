"""전략 3 찾기 5(12/28): 하루 안의 움직임이 뒤 수익과 이어지나. 야후 60분봉 2.9년, 종목 조건은 전날 기준(거래대금 3억, 움직임 3%, 상장 250일). 비용 0.2%.
특징 = 전날 애프터(16~20시), 프리장(4~9시반), 갭 전체, 첫 1시간, 첫 1시간 거래량, 전날 마지막 1시간, 이들을 평소 움직임으로 나눈 값. 산 때와 판 때 = 9:30→16:00, 10:30→16:00, 10:30→다음 날 16:00, 10:30→사흘 뒤 16:00, 16:00→다음 날 16:00(그 전에 안 특징만 씀).
고르기 = 절반 A·홀수 달, 확인 = 절반 B·짝수 달. 합격(결과 보기 전): 고르기 위·아래 10% 묶음 평균이 하루짜리 +0.7%·사흘짜리 +1.5% 이상이고 날짜 t 2.5 이상, 확인에서도 그 절반 이상이고 t 1.5 이상. 묶음이 많으니(80개 안팎) 우연히 한둘은 고르기를 통과할 수 있음.
결과: 84개 중 합격 없음."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy3"); from scan8 import *
def f1(a):
    s, d, z = a; I = ind(d); f = pd.DataFrame({"dv": I["dv"], "mv": I["mv"], "n": np.arange(len(d))}, index=d.index).shift(1); mi = z.index.hour * 60 + z.index.minute; dy = z.index.normalize(); R = z[(mi >= 570) & (mi < 960)]; g = R.groupby(R.index.normalize()); h1 = R[(R.index.hour == 9)]; h1.index = h1.index.normalize(); aft = z[mi >= 960].groupby(dy[mi >= 960]).c.last(); x = pd.DataFrame({"o": g.o.first(), "c": g.c.last(), "c1": h1.c, "v1": h1.v, "lst": g.c.last() / g.c.nth(-2).set_axis(g.size()[g.size() >= 2].index) - 1 if False else g.c.apply(lambda q: q.iloc[-1] / q.iloc[-2] - 1 if len(q) > 1 else np.nan), "a": aft}).dropna(subset=["o", "c", "c1"]); f = f.reindex(x.index); pc = x.c.shift(1); pa = x.a.shift(1).fillna(pc)
    F = pd.DataFrame({"전날 애프터": pa / pc - 1, "프리장": x.o / pa - 1, "갭": x.o / pc - 1, "첫 1시간": x.c1 / x.o - 1, "갭+첫 1시간": x.c1 / pc - 1, "첫 1시간 거래량": x.v1 / x.v1.rolling(20).mean().shift(1), "전날 마지막 1시간": x.lst.shift(1), "전날 수익": pc / x.c.shift(2) - 1}, x.index)
    for k in ("갭", "첫 1시간", "갭+첫 1시간"): F[k + "÷변동"] = F[k] / f.mv
    F["갭 뒤 되돌림"] = -np.sign(F["갭"]) * F["첫 1시간"] * (F["갭"].abs() > .03); F["당일 9:30"] = x.c / x.o - 1 - FEE; F["당일 10:30"] = x.c / x.c1 - 1 - FEE; F["다음 날"] = x.c.shift(-1) / x.c1 - 1 - FEE; F["사흘"] = x.c.shift(-3) / x.c1 - 1 - FEE; F["s"] = s; ok = (f.dv >= 3e8) & (f.mv >= .03) & (f.n >= 250) & (x.o >= 5) & (F["갭"].abs() < .6); return F[ok]
if __name__ == "__main__":
    D = data(); Z = pd.read_pickle(f"{SP}/bb/h1.pkl"); Z.update(pd.read_pickle(f"{SP}/bb/fill.pkl")[0]); L = sorted(Z); A = set(L[::2])
    with Pool(4) as p: X = pd.concat(p.map(f1, [(s, D[s], Z[s]) for s in L], chunksize=8))
    X = X.dropna(subset=["사흘"]); a, odd = X.s.isin(A).values, X.index.month % 2 == 1; P, C = X[a & odd], X[~a & ~odd]; t = lambda z, k, n: (lambda m: m.mean() / m.std() * len(m) ** .5 / n ** .5)(z.groupby(level=0)[k].mean()); R = []; N = 0
    for f in X.columns[:12]:
        early = f in ("전날 애프터", "프리장", "갭", "전날 마지막 1시간", "전날 수익", "갭÷변동")
        for y, n, m in (("당일 9:30", 1, .007), ("당일 10:30", 1, .007), ("다음 날", 2, .007), ("사흘", 3, .015)):
            if y == "당일 9:30" and not early: continue
            for sd in ("위", "아래"):
                N += 1; k = P[f].quantile(.9 if sd == "위" else .1); g = lambda z: z[z[f] >= k] if sd == "위" else z[z[f] <= k]; u, w = g(P), g(C); R.append((f, sd, round(float(k), 3), y, len(u), u[y].mean(), t(u, y, n), len(w), w[y].mean(), t(w, y, n), u[y].mean() >= m and t(u, y, n) >= 2.5 and w[y].mean() >= m / 2 and t(w, y, n) >= 1.5))
    R = pd.DataFrame(R, columns="특징 쪽 경계 판때 n 평균 t n2 평균b tb 합격".split()); print("묶음", N, "고르기", len(P), "확인", len(C), "전체 평균", {y: f"{X[y].mean():+.2%}" for y in ("당일 9:30", "당일 10:30", "다음 날", "사흘")}); fm = {k: (lambda x: f"{x:+.2%}") for k in ("평균", "평균b")}; print(R.sort_values("t", ascending=False).head(12).round(2).to_string(index=False, formatters=fm)); print("합격", R[R.합격].values.tolist())
