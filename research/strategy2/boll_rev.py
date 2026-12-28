"""전략 2 후보: 볼린저 밴드 이탈 + 평균회귀, 변동성 큰 종목(12/28 사용자 생각). 아래는 전부 결과를 보기 전에 정함.
[종목] 그날까지 자료로만 고름: 20일 평균 거래대금 3억 달러 이상, 60일 하루 평균 움직임(절댓값) 3% 이상, 5달러 이상, 상장 250일 이상.
[밴드] 교과서 그대로 20봉, 2표준편차. 사는 법 둘: 이탈 = 종가가 하단 아래로 처음 끝나면 그 종가에 매수. 복귀 = 하단 아래에 있다가 다시 안으로 들어온 종가에 매수.
[파는 법] 종가가 20봉 평균 이상이면 종가에 매도(평균회귀). 손절 = 산 가격 - 3 x ATR14(장중 닿으면, 시가가 더 낮으면 시가). 기간 제한 없음. 비용 0.2%.
[거르기] 없음 / 종가가 200일선 위(오르는 종목의 눌림만).
[자료] 일봉 2010~2026. 고르기 = 최근 5년(2021-12-24~) 중 이름 순서로 나눈 절반 A. 채점 = 안 본 절반 B의 최근 5년, 그리고 2010~2021년 전체.
[합격, 전부 만족] (1) 수수료 뺀 한 번 평균 +3% 이상이고 들고 있는 하루당 1% 이상(달력 날짜) (2) 주 단위로 묶은 t 2 이상 (3) 같은 종목을 아무 날에나 같은 방법으로 판 것보다 나음 (4) 5년 중 4년 이상 플러스 (5) 안 본 두 자료에서도 (2)(3)과 플러스.
[이웃] 밴드 10·15·25·30봉, 1.5·2.5표준편차, 손절 없음·2·4ATR, 움직임 2·4·5%가 같은 방향인지.
결과(일봉): 불합격. 평균까지 돌아오는 데 17일 안팎, 하루당 +0.03~0.18%."""
import sys, os, glob, numpy as np, pandas as pd; from multiprocessing import Pool; sys.dont_write_bytecode = True; SP = sys.argv[1]; FEE = .002
def ind(d, n=20, k=2.):
    c, h, l = d.c, d.h, d.l; pc = c.shift(1); tr = np.maximum(h - l, np.maximum((h - pc).abs(), (l - pc).abs())); m = c.rolling(n).mean(); s = c.rolling(n).std(ddof=0)
    return dict(lo=(m - k * s).values, mid=m.values, up=(m + k * s).values, atr=tr.rolling(14).mean().values, dv=(c * d.v).rolling(20).mean().values, mv=c.pct_change(fill_method=None).abs().rolling(60).mean().values, ma200=c.rolling(200).mean().values)
def trades(d, I, sig, ok, stop=3., old=250):
    """sig: 살 봉 True. 한 종목은 한 번에 하나만. 끝나지 않은 거래는 마지막 종가로."""
    o, h, l, c = (d[x].values for x in "ohlc"); n = len(c); T = []; i = old; mid, atr = I["mid"], I["atr"]; day = d.index.values
    S = np.flatnonzero(sig & ok); S = S[S >= old]; last = -1
    for i in S:
        if i <= last or i >= n - 1: continue
        p = c[i]; lim = p - stop * atr[i] if stop else -1.; x = c[-1]; why = "보유"; j = n - 1
        for j in range(i + 1, n):
            if l[j] <= lim: x = min(o[j], lim); why = "손절"; break
            if c[j] >= mid[j]: x = c[j]; why = "평균"; break
        T.append((day[i], day[j], x / p - 1 - FEE, why, j - i)); last = j
    return T
def setup(d, n=20, k=2., mv=.03, dv=3e8):
    I = ind(d, n, k); c = d.c.values; below = c < I["lo"]; pb = np.r_[False, below[:-1]]; ok = (I["dv"] >= dv) & (I["mv"] >= mv) & (c >= 5); up = c > I["ma200"]
    return I, {("이탈", ""): (below & ~pb, ok), ("복귀", ""): (~below & pb & (c < I["mid"]), ok), ("이탈", "200일선 위"): (below & ~pb, ok & up), ("복귀", "200일선 위"): (~below & pb & (c < I["mid"]), ok & up)}
def job(a):
    s, d, kw, stop = a; R = []
    I, Z = setup(d, **kw)
    for key, (sig, ok) in Z.items(): R += [(s, *key, *t) for t in trades(d, I, sig, ok, stop)]
    return R
def rnd(a):
    """같은 종목, 같은 조건의 아무 날: 평균 아래에 있는 날을 무작위로 골라 같은 방법으로 팖(종목마다 신호 수의 3배까지)"""
    s, d, seed = a; I, Z = setup(d); g = np.random.default_rng(seed); R = []
    for f in ("", "200일선 위"):
        ok = Z[("이탈", f)][1]; c = d.c.values; q = np.flatnonzero(ok & (c < I["mid"])); sig = np.zeros(len(c), bool); sig[g.permutation(q)[:max(1, len(q) // 6)]] = True; R += [(s, "아무날", f, *t) for t in trades(d, I, sig, ok)]
    return R
COL = "s ent flt d e r why bars".split()
def frame(L): x = pd.DataFrame([r for q in L for r in q], columns=COL); x["d"] = pd.to_datetime(x.d); x["e"] = pd.to_datetime(x.e); x["day"] = (x.e - x.d).dt.days; return x
def wk(x): w = x.groupby(x.d.dt.to_period("W")).r.mean(); return w.mean() / w.std(ddof=1) * len(w) ** .5 if len(w) > 5 else float("nan")
def desc(x):
    if len(x) < 5: return f"{len(x)}번"
    w, q = x.r[x.r > 0], x.r[x.r <= 0]; return f"{len(x):5d}번 승 {(x.r > 0).mean():.0%} 평균 {x.r.mean():+.2%} 중간 {x.r.median():+.2%} (이길 때 {w.mean():+.1%} 질 때 {q.mean():+.1%}) 보유 {x.day.mean():.1f}일 하루당 {x.r.sum() / max(1, x.day.sum()):+.2%} 주t {wk(x):.1f} 손절 {(x.why == '손절').mean():.0%} 최악 {x.r.min():+.0%}"
def load():
    D = {}; [D.update(pd.read_pickle(f)) for f in sorted(glob.glob(f"{SP}/bb/d/*.pkl"))]; return D
if __name__ == "__main__":
    D = load(); L = sorted(D); A = set(L[::2]); cut = pd.Timestamp("2021-12-24"); print("종목", len(D), "마지막", max(d.index[-1] for d in D.values()).date())
    with Pool(4) as p: X = frame(p.map(job, [(s, D[s], {}, 3.) for s in L], chunksize=20)); Y = frame(p.map(rnd, [(s, D[s], i) for i, s in enumerate(L)], chunksize=20))
    X.to_pickle(f"{SP}/bb/X.pkl"); Y.to_pickle(f"{SP}/bb/Y.pkl"); V = [("A 최근5년(고르기)", lambda x: x.s.isin(A) & (x.d >= cut)), ("B 최근5년(안 봄)", lambda x: ~x.s.isin(A) & (x.d >= cut)), ("2010~2021(안 봄)", lambda x: x.d < cut)]
    for e, f in (("이탈", ""), ("복귀", ""), ("이탈", "200일선 위"), ("복귀", "200일선 위")):
        x = X[(X.ent == e) & (X.flt == f)]; y = Y[Y.flt == f]; print(f"\n## {e} {f}")
        for n, g in V: z = x[g(x)]; print(f"  {n}: {desc(z)}\n      아무 날 {y[g(y)].r.mean():+.2%} | 해마다", {int(k): f"{v:+.1%}" for k, v in z.groupby(z.d.dt.year).r.mean().items()})
