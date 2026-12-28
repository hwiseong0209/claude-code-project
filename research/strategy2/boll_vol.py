"""볼린저 + 거래량으로 신호 추리기(12/28 사용자 요청). 바탕 = 전략 2(4시간봉 2.5표준편차 이탈, 20봉 평균·5일에 매도, 손절 -20%). 거래량은 정규장 봉에만 있음(야후 프리·애프터는 0)이라 신호 때까지 끝난 마지막 정규장 봉까지만 씀.
[거래량 특징, 결과 보기 전에 정함]
 봉거래량 = 마지막 정규장 4시간봉 거래량 / 같은 자리 봉 앞 20일 평균. 5일거래량 = 앞 5일 평균 / 앞 60일 평균(어제까지). 하락쏠림 = 최근 5일 정규장 1시간봉 거래량 중 내린 봉의 몫. 식음 = 마지막 정규장 봉 / 최근 5일 같은 자리 봉 중 최대(작을수록 절정이 지남).
 MFI = 거래량 넣은 RSI(4시간봉 14개, 볼린저가 직접 권한 짝). 가중밴드 = 거래량 가중 평균·표준편차로 다시 잰 이탈 깊이. 회전 = 최근 5일 거래대금 / 앞 60일 거래대금.
[고르기] 이름 순서 절반 A에서 특징마다 셋으로 나눠(경계도 A에서) 제일 나은 묶음을 봄. [합격] A에서 나머지보다 +1.0%p 이상 낫고, 같은 경계로 안 본 절반 B에서도 +0.7%p 이상 낫고, 2024~25와 2026 양쪽에서 나으며, 2.25·2.75표준편차에서도 같은 방향. 거래가 원래의 30% 이상 남음.
결과: '하락쏠림 높음'(0.59 이상)이 가장 뚜렷하게 합격(178번 +4.29%, 승 65%, 나머지 386번 +1.14%) -> boll_vol2.py, boll_vol3.py. MFI 낮음도 기준은 넘지만 효과가 작음. 신호 봉의 거래량 급증은 불합격."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy2"); from boll_acct import *; from boll_full import full
def vf(a):
    s, d, z, ts = a; mi = z.index.hour * 60 + z.index.minute; r = z[(mi >= 570) & (mi < 960) & (z.v > 0)]; b = r.groupby(r.index.floor("4h")).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum")); slot = b.index.hour; rel = b.v / b.groupby(slot).v.transform(lambda q: q.rolling(20).mean().shift(1)); cool = b.v / b.groupby(slot).v.transform(lambda q: q.rolling(5).max()); tp = (b.h + b.l + b.c) / 3; mf = tp * b.v; up = mf.where(tp > tp.shift(1), 0.).rolling(14).sum(); dn = mf.where(tp < tp.shift(1), 0.).rolling(14).sum(); mfi = 100 * up / (up + dn)
    dv = r.v.where(r.c < r.c.shift(1), 0.); dd_ = dv.rolling(35).sum() / r.v.rolling(35).sum(); w = b.v.rolling(10).sum(); m = (b.c * b.v).rolling(10).sum() / w; sd = np.sqrt(((b.c ** 2 * b.v).rolling(10).sum() / w - m ** 2).clip(lower=0)); v5 = (d.v.rolling(5).mean() / d.v.rolling(60).mean()); val = (d.c * d.v); tr = val.rolling(5).mean() / val.rolling(60).mean(); be = b.index + pd.Timedelta("4h"); re_ = r.index + pd.Timedelta("1h"); R = []
    for t, p in ts:
        i = be.searchsorted(t, side="right") - 1; j = re_.searchsorted(t, side="right") - 1; k = d.index.searchsorted(t.normalize()) - 1; R.append((s, t, rel.iloc[i], v5.iloc[k], dd_.iloc[j], cool.iloc[i], mfi.iloc[i], (m.iloc[i] - p) / sd.iloc[i], tr.iloc[k]))
    return R
F = "봉거래량 5일거래량 하락쏠림 식음 MFI 가중밴드 회전".split()
def add(X, D, Z, pool, C): L = [(s, D[s], Z[s], [(t, C[s].iloc[max(C[s].index.searchsorted(t, side="right") - 1, 0)]) for t in g.d]) for s, g in X.groupby("s")]; V = pd.DataFrame([r for q in pool.map(vf, L, chunksize=8) for r in q], columns=["s", "d"] + F); return X.merge(V, on=["s", "d"], how="left")
if __name__ == "__main__":
    D, Z, _ = full(); C = {s: (lambda b: pd.Series(b.c.values, b.index + pd.Timedelta("4h")))(bars(z)) for s, z in Z.items()}; A = set(sorted(Z)[::2]); T = {}
    with Pool(4) as p:
        for K in (2.25, 2.5, 2.75): T[K] = add(table(Z, D, p, cap=5, K=K).drop(columns="path"), D, Z, p, C)
    pd.to_pickle((T, C), f"{SP}/bb/vol.pkl"); X = T[2.5]; a = X.s.isin(A); print("신호", len(X), "거래량 값 빈 것", int(X[F].isna().any(axis=1).sum()), "| 전체", desc(X)); f = lambda z: f"{z.r.mean():+.2%}({len(z)}, 승{(z.r > 0).mean():.0%})"
    for k in F:
        q = X[a][k].quantile([1 / 3, 2 / 3]).values; g = np.digitize(X[k], q); print(f"\n{k} 경계 {q.round(2)}"); 
        for n, m in (("A", a), ("B", ~a), ("24~25", X.d < "2026"), ("26", X.d >= "2026")): print(f"   {n}: 낮음 {f(X[m & (g == 0)])} 중간 {f(X[m & (g == 1)])} 높음 {f(X[m & (g == 2)])}")
        for K in (2.25, 2.75): y = T[K]; h = np.digitize(y[k], q); print(f"   {K}σ: 낮음 {f(y[h == 0])} 중간 {f(y[h == 1])} 높음 {f(y[h == 2])}")
