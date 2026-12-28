"""볼린저 평균회귀 4시간봉 3차(12/28): 후보 = 2.5표준편차 이탈 종가 매수, 20봉 평균 닿으면 매도, 손절 -20%, 60일 하루 평균 움직임 4% 이상, 거래대금 3억 달러 이상(개별 주식).
사용자 조건: 보유 5일을 넘지 않게, 수익은 보유일에 비례해도 됨. 그래서 5일(달력)이 지나면 그 봉 종가에 매도하는 것도 봄.
결과 보기 전 정함: 계좌는 하나, 신호가 겹치면 거래대금이 큰 종목부터(사용자가 돈 몰리는 종목을 원함). 자리 1개(전액)·2개(반씩)·5개. 고른 방법이 운인지 보려고 무작위로 골랐을 때 200번과 비교. 매수 늦음 = 다음 봉 시가.
합격: 거래마다 평균 +2.5% 이상(5일 x 하루 0.5%), 보유 평균 5일 이하, 2024·2025·2026 모두 플러스, 자리 1개 계좌가 같은 기간 QQQ 보유와 단순 250일선 3배보다 나음, 무작위로 골라도 중간값이 플러스.
결과(5일 지나면 매도): 532번 +2.14%, 보유 4.0일, 세 해 모두 플러스(+4.2·+3.1·+1.4%로 줄어듦). 최근 자료에서는 통과."""
from boll_4h import *
def cand(a):
    s, d, z, K, m, st, cap, late = a; b = bars(z); f = prep(d, b); I = ind(b); o, h, l, c = (b[x].values for x in "ohlc"); n = len(c); sd = (I["up"] - I["mid"]) / 2; dep = (I["mid"] - c) / np.where(sd > 0, sd, np.nan); t = b.index; hit = dep >= K; S = np.flatnonzero(hit & ~np.r_[False, hit[:-1]] & ((f.dv >= 3e8) & (f.mv >= m) & (f.n >= 250)).values & (c >= 5)); R = []; last = -1; H4 = pd.Timedelta(hours=4)
    for i in S[S >= 60]:
        if i <= last or i >= n - 1: continue
        p = o[i + 1] if late else c[i]; lim = p * (1 - st) if st else -1.; x, w, j = c[-1], "보유", n - 1
        for j in range(i + 1, n):
            if l[j] <= lim: x = min(o[j], lim); w = "손절"; break
            if c[j] >= I["mid"][j]: x = c[j]; w = "평균"; break
            if cap and (t[j] - t[i]).total_seconds() >= cap * 86400: x = c[j]; w = "기간"; break
        R.append((s, t[i] + H4, t[j] + H4, x / p - 1 - FEE, w, f.dv.values[i], dep[i], f.mv.values[i], c[i + 1:j + 1] / p - 1)); last = j
    return R
def table(Z, D, pool, K=2.5, m=.04, st=.2, cap=0, late=False): X = pd.DataFrame([r for q in pool.map(cand, [(s, D[s], Z[s], K, m, st, cap, late) for s in Z], chunksize=8) for r in q], columns="s d e r why dv dep mv path".split()); X["day"] = (X.e - X.d).dt.total_seconds() / 86400; return X.sort_values(["d", "dv"], ascending=[True, False]).reset_index(drop=True)
def acct(X, slots, key="dv", rng=None):
    """한 번에 slots개까지, 자리마다 그때 계좌의 1/slots. 겹치면 key 큰 것부터"""
    Y = X.assign(k=rng.random(len(X)) if rng is not None else X[key]).sort_values(["d", "k"], ascending=[True, False]); op, take = [], []
    for r in Y[["d", "e", "r", "s"]].itertuples():
        op = [x for x in op if x[0] > r.d]
        if len(op) < slots and r.s not in [x[1] for x in op]: op.append((r.e, r.s)); take.append(r.Index)
    T = X.loc[take].sort_values("e"); eq = np.cumprod(1 + T.r.values / slots); return T, eq
dd = lambda e: (e / np.maximum.accumulate(np.r_[1, e])[1:] - 1).min()
if __name__ == "__main__":
    D = load(); Z = pd.read_pickle(f"{SP}/bb/h1.pkl"); mo = 35; g = np.random.default_rng(0)
    with Pool(4) as p:
        V = [("기본", {}), ("5일 지나면 매도", dict(cap=5)), ("3일 지나면 매도", dict(cap=3)), ("5일 + 다음 봉 시가에 삼", dict(cap=5, late=True)), ("이웃 2.25σ 5일", dict(cap=5, K=2.25)), ("이웃 2.75σ 5일", dict(cap=5, K=2.75)), ("이웃 움직임 3.5% 5일", dict(cap=5, m=.035)), ("이웃 움직임 5% 5일", dict(cap=5, m=.05)), ("이웃 손절 -15% 5일", dict(cap=5, st=.15)), ("이웃 손절 -10% 5일", dict(cap=5, st=.1))]
        for n, kw in V:
            X = table(Z, D, p, **kw); y = X.groupby(X.d.dt.year).r.mean(); print(f"## {n}: {desc(X)} | 5일 넘긴 {(X.day > 5.2).mean():.0%} | 해마다", {int(k): f"{v:+.1%}" for k, v in y.items()})
            if n in ("기본", "5일 지나면 매도", "5일 + 다음 봉 시가에 삼"):
                for k in (1, 2, 5):
                    T, e = acct(X, k); q = [acct(X, k, rng=g)[1][-1] - 1 for _ in range(60)]; yy = {int(a): f"{np.prod(1 + v / k) - 1:+.0%}" for a, v in T.groupby(T.e.dt.year).r}; print(f"   자리 {k}개: {len(T)}번(월 {len(T) / mo:.1f}) 한 번 {T.r.mean():+.2%} 승 {(T.r > 0).mean():.0%} 보유 {T.day.mean():.1f}일 계좌 {e[-1] - 1:+.0%} 낙폭 {dd(e):.0%} {yy} | 무작위로 골라 중간 {np.median(q):+.0%} 하위10% {np.quantile(q, .1):+.0%}")
            if n == "5일 지나면 매도": X.drop(columns="path").to_pickle(f"{SP}/bb/C5.pkl")
