"""전략 찾기, 메이저만(12/28 사용자: "이상한 종목하지말고 메이저만"). 그때 시총 500억 달러 이상, 거래대금 3억 달러 이상, 하루 움직임 2% 이상. 다음 날 시가 매수, 5거래일째 종가 매도(또는 적힌 조건), 손절 -15%, 비용 0.2%.
[방법 9가지, 결과 보기 전에 정함] 1 하루 -6%↓ 2 하루 급락(평소 움직임의 -3배) 3 5일 -12%↓ 4 200일선 위에서 5일 -8%↓ 5 200일선 위 + 20일 저가 이탈 6 4시간봉 RSI 30↓(전략 1과 같은 매수, RSI 40·이익이거나 5일에 매도) 7 60일 신고가 + 거래량 1.5배 8 갭 +5%↑ 뒤 종가가 시가 위(실적 뒤 따라가기) 9 20일 +20%↑ 뒤 3일 쉼(-3~-8%).
[합격] 최근 3년 한 번 +1.0% 이상, 주 t 2.5 이상, 종목 절반 A·B 모두 플러스, 2024·25·26 모두 플러스, 같은 회사들의 아무 날보다 +0.7%p 이상, 안 쓴 2022~23년도 플러스. 큰 회사는 2배짜리 상품이 있어 +1%라도 쓸모가 있음.
결과: 합격 없음. '5일 -12%'가 +1.94%(t 2.5)로 제일 낫지만 2024년 -0.3%. 신고가 -0.1%, 갭 상승 버팀 -1.4%."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from drop20 import *; from major_cap import cap, shares; from concurrent.futures import ThreadPoolExecutor as TP
def elig(d, cs, lo="2021-12-24"): I = ind(d); v = shares(*cs).reindex(d.index.union(shares(*cs).index)).ffill().bfill().reindex(d.index) * d.c; return ((v >= 5e10) & (I["dv"] >= 3e8) & (I["mv"] >= .02) & (np.arange(len(d)) >= 250) & (d.index >= lo)).values
def nine(a):
    s, d, cs, z = a; ok = elig(d, cs); R = []
    if not ok.any(): return R
    o, h, l, c, v = (d[x] for x in "ohlcv"); r = c.pct_change(); sg = r.rolling(60).std().shift(1); up = c > c.rolling(200).mean(); r5 = c / c.shift(5) - 1; r3 = c / c.shift(3) - 1
    S = {"1 하루 -6%": r <= -.06, "2 평소의 -3배 급락": r <= -3 * sg, "3 5일 -12%": r5 <= -.12, "4 상승세에서 5일 -8%": up & (r5 <= -.08), "5 상승세에서 20일 저가": up & (c < l.rolling(20).min().shift(1)), "7 60일 신고가+거래량": (c > h.rolling(60).max().shift(1)) & (v > 1.5 * v.rolling(20).mean().shift(1)), "8 갭 +5% 버팀": (o / c.shift(1) >= 1.05) & (c > o), "9 급등 뒤 3일 쉼": (c.shift(3) / c.shift(23) >= 1.2) & r3.between(-.08, -.03)}
    for k, q in S.items(): R += [(s, k, *t) for t in run(d, np.flatnonzero(ok & q.values), 5, .15)]
    for f in range(5): R += [(s, "아무 날", *t) for t in run(d, np.flatnonzero(ok)[f::5], 5, .15)]
    if z is not None:
        g = z.groupby(z.index.floor("4h")); b = g.agg(o=("o", "first"), l=("l", "min"), c=("c", "last")); x = b.c.diff(); u, w = x.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(), (-x.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean(); q = (100 - 100 / (1 + u / w)).values; e = pd.Series(ok, d.index).shift(1).reindex(b.index.normalize(), method="ffill").fillna(False).values.astype(bool); C, Lw, Op, t = b.c.values, b.l.values, b.o.values, b.index; i = 60; arm = True
        while i < len(C) - 1:
            arm |= q[i] > 30
            if not (arm and e[i] and q[i] <= 30 and t[i].hour < 20): i += 1; continue
            p = C[i]; lim = p * .85; y, wh, j = C[-1], "보유", len(C) - 1
            for j in range(i + 1, len(C)):
                if Lw[j] <= lim: y, wh = min(Op[j], lim), "손절"; break
                if (q[j] >= 40 and C[j] / p - 1 > FEE) or (t[j] - t[i]).total_seconds() >= 5 * 86400: y, wh = C[j], "매도"; break
            R.append((s, "6 4시간봉 RSI 30", t[i], t[i], t[j], y / p - 1 - FEE, wh, 0.)); arm = q[j] > 30; i = j + 1
    return R
if __name__ == "__main__":
    D = data(); Z = pd.read_pickle(f"{SP}/bb/h1.pkl"); Z.update(pd.read_pickle(f"{SP}/bb/fill.pkl")[0]); P = pd.read_pickle(f"{SP}/bb/cap.pkl")[1]; L = [s for s, d in D.items() if len(d) > 260 and (lambda I: ((I["dv"] >= 3e8) & (I["mv"] >= .02) & (d.index >= "2021-12-24")).any())(ind(d))]; need = [s for s in L if P.get(s) is None]; P.update(dict(TP(16).map(cap, need))); pd.to_pickle(P, f"{SP}/bb/capall.pkl"); G = [s for s in L if P.get(s) is not None and len(P[s][0])]; print("후보", len(L), "시총 있음", len(G))
    with Pool(4) as p: X = fr(p.map(nine, [(s, D[s], P[s], Z.get(s)) for s in G], chunksize=10))
    X.to_pickle(f"{SP}/bb/majors.pkl"); A = set(sorted(G)[::2]); X["d"] = pd.to_datetime(X.d); N = X[X.d >= CUT]; b = N[N.k == "아무 날"].r.mean(); print("메이저 종목 수", N[N.k == "아무 날"].s.nunique(), sorted(N[N.k == "아무 날"].s.value_counts().index[:70]))
    for k in sorted(X.k.unique()):
        x = N[N.k == k]; q = X[(X.k == k) & (X.d < CUT)]; a = x.s.isin(A); y = x[x.d >= "2024"].groupby(x.d.dt.year).r.mean(); ok = x.r.mean() >= .01 and wk(x) >= 2.5 and x.r[a].mean() > 0 and x.r[~a].mean() > 0 and (y > 0).all() and x.r.mean() - b >= .007 and (not len(q) or q.r.mean() > 0); print(f"{k}: {desc(x)} | A {x.r[a].mean():+.2%} B {x.r[~a].mean():+.2%} | {({int(i): f'{j:+.1%}' for i, j in y.items()})} | 22~23 {q.r.mean() if len(q) else 0:+.2%}({len(q)}) {'합격' if ok else '-'}")
