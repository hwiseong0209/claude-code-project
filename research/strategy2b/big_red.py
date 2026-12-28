"""전략 2 후보(12/28 사용자, GDXU 토스 120분봉 사진): "저 거대음봉마냥 5평선을 물고 쭉 늘어질때 매수하고 다음봉에팔기, 저정도 크기여야해".
사진의 봉: 시가 55.56 고가 56.01 종가=저가 52.90(시가 대비 -4.8%), 5이평 근처에서 시작해 아래로 길게. 한국 낮 12시(미국 일요일 밤, 주간거래) 봉이라 우리 자료(야후 1시간봉, 미국 장전·정규·장후)에는 그 시간이 없음 -> 있는 시간만으로 시험.
규칙: 한국 시간 2시간 단위로 묶은 120분봉. 음봉 몸통(종가/시가-1)이 -4.5% 이하 + 그 봉 고가가 앞 5봉 종가 평균(5이평) 이상(이평을 물고 내려옴). 그 봉 종가에 사고 다음 봉 종가에 팖. 비용 0.2%.
합격(결과 보기 전, 모두): (1) GDXU(2024-02~2026-12) 30번 이상, 평균 플러스 t 2.5 이상, 보유 하루당 +1% 이상 (2) 2024·2025·2026 모두 플러스 (3) 이웃 4개(몸통 -3.5%·-5.5%, 5이평 조건 없음, 2봉 뒤 팖) 중 3개 이상 플러스 (4) 안 본 3배 상품 21개(최근 2년) 합쳐서 평균 플러스 t 2 이상, 신호 있는 상품의 60% 이상 플러스 (5) GDXU 아무 봉에서 산 것(같은 횟수, 1000번)보다 평균이 97.5% 위.
결과: 불합격(1·2·3·4·5 모두). GDXU 120번 승 51% 평균 +0.23% t 0.6, 2024 -0.59%, 이웃 +0.12~+0.45%(t 1.6 이하), 아무 봉 산 것보다 좋은 비율 6.5%(97.5% 못 넘음). 안 본 21개 605번 평균 -0.09%, 21개 중 10개만 플러스. 신호 대부분이 한국 22시 봉(미국 장 시작 무렵)."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; FEE = .002
U21 = "SOXL TQQQ TECL KORU FAS TNA UPRO LABU YINN CURE DFEN DPST EDC ERX GUSH MIDU NAIL UDOW UTSL WANT NUGT".split()
def b2(z):
    k = z.copy(); k.index = k.index.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("Asia/Seoul"); k = k[k.index.notna()]
    return k.resample("2h").agg({"o": "first", "h": "max", "l": "min", "c": "last", "v": "sum"}).dropna(subset=["c"])
def sig(b, body=-.045, ma=True, hold=1):
    o, h, c = b.o.values, b.h.values, b.c.values; m5 = pd.Series(c).rolling(5).mean().shift(1).values; n = len(c); R = []
    for i in np.flatnonzero((c / o - 1 <= body) & ((h >= m5) if ma else True)):
        if i + hold < n: R.append((b.index[i], b.index[i + hold], c[i + hold] / c[i] - 1 - FEE))
    return pd.DataFrame(R, columns="d e r".split())
def st(X):
    if len(X) < 2: return f"{len(X)}번"
    hd = (X.e - X.d).dt.total_seconds().mean() / 86400; y = X.groupby(X.d.dt.year).r.agg(["mean", "size"])
    return f"{len(X)}번 승 {(X.r > 0).mean():.0%} 평균 {X.r.mean():+.2%} t {X.r.mean() / X.r.std() * np.sqrt(len(X)):.1f} 보유 {hd * 24:.0f}시간 하루당 {X.r.mean() / hd:+.1%} | " + " ".join(f"{k} {v['mean']:+.2%}({int(v['size'])})" for k, v in y.iterrows())
if __name__ == "__main__":
    O = {}
    for fl in ("pairs", "pairs2", "pairs3"): O.update(pd.read_pickle(f"{SP}/bb/{fl}.pkl")[1])
    b = b2(O[("GDXU", "h")]); X = sig(b); print("## GDXU:", st(X)); print("   신호", [(f"{d:%y-%m-%d %H시}", f"{r:+.1%}") for d, r in zip(X.d, X.r)])
    for lab, kw in (("몸통 -3.5%", dict(body=-.035)), ("몸통 -5.5%", dict(body=-.055)), ("5이평 조건 없음", dict(ma=False)), ("2봉 뒤 팖", dict(hold=2))): print(f"   이웃 {lab}: {st(sig(b, **kw))}")
    a = b.c.shift(-1).values / b.c.values - 1 - FEE; a = a[~np.isnan(a) & (b.index >= "2024-02-01")]; g = np.random.default_rng(3); M = np.array([g.choice(a, len(X)).mean() for _ in range(1000)]); print(f"   아무 봉 산 것 평균 {a.mean():+.2%}, 같은 횟수 1000번 97.5% {np.quantile(M, .975):+.2%}, 신호보다 좋은 비율 {(M >= X.r.mean()).mean():.1%}")
    P = {k: sig(b2(O[(k, "h")])) for k in U21}; A = pd.concat(P.values()); ok = [k for k, v in P.items() if len(v)]; print(f"## 안 본 21개: {st(A)} | 신호 있는 상품 {len(ok)}개 중 플러스 {sum(P[k].r.mean() > 0 for k in ok)}개 | " + " ".join(f"{k} {len(P[k])}번 {P[k].r.mean():+.1%}" for k in ok))
