"""12/28 사용자: "당시의 거래량 거래대금 변동성이 최근의 속슬정도인 종목이 있으면 그걸로 시험해봐 과거든 언제든". 1990~2026 일봉 968종목(지금 상장된 주식 921 + ETF·예전 대형주. 사라진 종목은 자료 없음), 떨어지는 쪽·공포지수 상품은 뺌.
최근 속슬 = 2024-12-24~2026-12-24 중간값: 20일 평균 거래대금 39.6억 달러, 60일 평균 하루 움직임 5.5%. 그때 값(전날까지, 5거래일 이어짐)이 (나) 거래대금 70%·움직임 80% 이상(27.7억·4.4%) (가) 둘 다 100% 이상.
규칙은 전략 1 그대로. 옛날은 4시간봉이 없어 하루를 시가·종가 두 점으로 보고 RSI 7로 흉내(old.py에서 진짜 240분 RSI와 제일 가까운 길이, 수익 안 보고 고름). 1차 30 이하, 2차 매도 전 첫 하락 점(RSI·가격이 1차보다 낮음), 40 이상+이익 매도, -20% 손절, 비용 0.2%.
합격(결과 보기 전): (나) 속슬 뺀 것에서 30번 이상, 한 번 +2% 이상, 승률 75% 이상, 같은 종목·같은 때 아무 때 산 것보다 +1%p 이상, 달로 묶은 t 2 이상, 제일 좋은 3번을 빼도 플러스, 2023년까지와 2024년부터가 둘 다 플러스.
결과: 평균만 기준에 조금 모자라 불합격(+1.89%, 기준 +2%). 47종목 151번 승 86%, 아무 때 +0.31%, 달 t 3.0, 좋은 3번 빼면 +1.49%. (가) 100% 이상은 21번 -0.49%(2021년 GME·AMC 손절)."""
import sys, numpy as np, pandas as pd; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, "/home/user/claude-code-project/research/rsi/validate"); from core import wilder, FEE; from multiprocessing import Pool
BAD = set("SOXS SQQQ TZA FAZ SPXS SPXU SDS QID UVXY UVIX VXX SKF TSLQ TSLZ TSLS NVD NVDQ MSTZ LABD ETHD YANG BOIL KOLD SCO SDOW".split()); DVM, MVM = 3.96e9, .055
def series(d): v = np.column_stack([d.o.values, d.c.values]).ravel(); lo = np.minimum(np.column_stack([d.o.values, d.l.values]).ravel(), v); return v, lo, wilder(v, 7)
def trade(v, lo, r, i):
    p1 = v[i]; p2 = 0; av = p1; lim = p1 * .8; x = v[-1]; w = "보유"; j = i
    while j + 1 < len(v):
        j += 1
        if lo[j] <= lim: x = min(lim, v[j]) if j % 2 == 0 else lim; w = "손절"; break
        if r[j] >= 40 and v[j] / av - 1 - FEE > 0: x = v[j]; w = "매도"; break
        if not p2 and v[j] < v[j - 1] and r[j] < r[i] and v[j] < p1: p2 = v[j]; av = 2 / (1 / p1 + 1 / p2)
    return .5 * (x / p1 - 1 - FEE) + (.5 * (x / p2 - 1 - FEE) if p2 else 0), w, j
def job(a):
    s, d = a; d = d[(d.v > 0) & (d.c > 0) & (d.o > 0) & (d.l > 0)]
    if len(d) < 80: return []
    dv, mv = (d.c * d.v).rolling(20).mean(), d.c.pct_change().abs().rolling(60, min_periods=30).mean(); R = []
    F = {n: ((dv >= a * DVM) & (mv >= b * MVM)).astype(float).rolling(5).min().shift(1).fillna(0).values.astype(bool) for n, a, b in (("나", .7, .8), ("가", 1, 1))}
    if not F["나"].any(): return []
    v, lo, r = series(d); t = d.index; N = len(v)
    for n, f in F.items():
        ok = np.repeat(f, 2); i = 60; arm = True
        while i < N - 1:
            arm |= r[i] > 30
            if not (arm and r[i] <= 30 and ok[i]): i += 1; continue
            x, w, j = trade(v, lo, r, i); R.append((s, n, t[i // 2], t[j // 2], x, w)); arm = w == "매도"; i = j + 1
        R += [(s, n + "0", t[i // 2], t[i // 2], trade(v, lo, r, i)[0], "") for i in np.flatnonzero(ok)[::3] if 60 <= i < N - 1]
        R += [(s, n + "일", t[k], t[k], 0., "") for k in np.flatnonzero(f)]
    return R
def tm(x): m = x.groupby(x.d.dt.to_period("M")).r.mean(); return m.mean() / m.std() * len(m) ** .5 if len(m) > 2 else np.nan
if __name__ == "__main__":
    D = {s: d for s, d in pd.read_pickle(f"{SP}/bb/alltime.pkl").items() if s not in BAD}
    with Pool(4) as p: X = pd.DataFrame([r for q in p.map(job, D.items(), chunksize=16) for r in q], columns="s k d e r w".split())
    X.to_pickle(f"{SP}/bb/anytime.pkl"); so = X[(X.s == "SOXL") & (X.k == "나") & (X.d >= "2024-12-24")]; print("흉내 확인, 속슬 최근 2년:", len(so), f"{so.r.mean():+.2%} 승 {(so.r > 0).mean():.0%} (진짜 4시간봉은 43번 +5.36% 승 91%)")
    for n in ("가", "나"):
        x = X[(X.k == n) & (X.s != "SOXL")].sort_values("d"); b = X[(X.k == n + "0") & (X.s != "SOXL")]; q = np.sort(x.r)[:-3]; st = x.w == "손절"; h = (x.e - x.d).dt.days; print(f"\n({n}) 속슬 뺀 {x.s.nunique()}종목 {len(x)}번 승 {(x.r > 0).mean():.0%} 평균 {x.r.mean():+.2%} 중간 {x.r.median():+.2%} 손절 {st.sum()}번(평균 {x.r[st].mean():+.1%}) 보유 중간 {h.median():.0f}일 | 아무 때 {b.r.mean():+.2%}({len(b)}) | 달 t {tm(x):.1f} | 좋은 3번 빼면 {q.mean():+.2%}")
        for u, e in ((1990, 1999), (2000, 2002), (2003, 2007), (2008, 2009), (2010, 2019), (2020, 2021), (2022, 2023), (2024, 2024), (2025, 2025), (2026, 2026)):
            z, y = x[x.d.dt.year.between(u, e)], b[b.d.dt.year.between(u, e)]
            if len(z): print(f"   {u}~{e}: {len(z)}번 승 {(z.r > 0).mean():.0%} {z.r.mean():+.2%} 손절 {(z.w == '손절').sum()} 아무 때 {y.r.mean():+.2%} | {z.s.value_counts().head(9).to_dict()}")
        if n == "나": g = x.groupby("s").r.agg(["size", "mean"]).sort_values("size", ascending=False).head(24); print("   종목별", {s: f"{int(a)}번 {m:+.1%}" for s, a, m in g.itertuples()}); print("   레버리지 상품만", (lambda z: f"{len(z)}번 {z.r.mean():+.2%} 승 {(z.r > 0).mean():.0%} {z.s.value_counts().to_dict()}")(x[x.s.isin("TQQQ TNA FAS UYG QLD SSO UPRO SPXL ERX DIG URE DRN TECL LABU YINN NVDL TSLL CONL BITX ETHU MSTU MSTX NUGT JNUG UCO".split())]))
