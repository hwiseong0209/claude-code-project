"""전략 2 후보: 금 섹터(12/28 사용자: "금섹터도 좋고"). 전략 1 규칙을 그대로 금 레버리지 상품에: NUGT(금광주 2배), UGL(금 2배), AGQ(은 2배). 12/28 사용자 "금광 3배는어때" -> GDXU(금광주 3배 ETN, 자료는 야후에서 새로 받음 pairs3.pkl) 같은 기준으로 추가. 12/28 사용자 "Wti 래버리지" -> UCO(WTI 원유 2배)도 같은 기준으로. 12/28 사용자 "유프로가 좋은거아님?" -> UPRO(S&P500 3배)도 같은 기준으로. 자기 4시간봉 RSI, 1시간봉(2024-12-30~), 비용 0.2%, 손절 1차 -20%. 통장은 koru.py와 같음(속슬이 먼저, 빈 때만 금, 속슬 1차가 오면 팔고 갈아탐).
합격(koru.py와 같은 기준, 결과 보기 전, 상품마다): (1) 보유 하루당 +1% 이상 (2) 2025·2026 모두 플러스 (3) 1차 RSI 28·32도 하루당 플러스 (4) 통장이 전략 1만(+618%)보다 +50%p 이상, 최대 낙폭 3%p 넘게 안 깊어짐 (5) 아무 때 산 것 30번보다 한 번 평균이 95% 위 (6) 통장이 아무 때 산 통장 30번의 90% 위.
결과: 셋 다 불합격. NUGT 32번 +1.09% 하루당 +0.31%, 2026 -0.3%, 통장 +484%/-37%. UGL 35번 +0.53% 하루당 +0.19%, 통장 +547%/-36%. AGQ 36번 -0.90%, 통장 +444%/-37%. 셋 다 속슬만(+618%/-36%)보다 통장이 나빠짐. 속슬과 하루 상관 0.26~0.37로 낮고 겹침 37~50%.
GDXU(3배): 불합격. 32번 승 81% +1.30% 손절 6 하루당 +0.37%, 2025 +5.3% 2026 -1.1%, RSI 28·32 하루당 +0.43·+0.61%, 통장 +417%/-44%. 아무 때 산 것보다 한 번 평균은 나음(좋은 비율 13%)이지만 95% 못 넘음. 하루 거래대금 1.7억 달러, ETN(발행사 신용 위험).
UCO(WTI 2배): 불합격. 24번 승 83% 평균 -1.54% 손절 4 보유 7.9일 하루당 -0.19%, 2025 -2.1% 2026 -1.0%, RSI 28·32도 마이너스, 아무 때 산 것(+0.07%)보다 나쁨(좋은 비율 100%). 통장 +640%/-36%이지만 아무 때 산 UCO 통장 가운데 +672%보다 낮음. 속슬과 겹침 33%, 상관 0.00으로 가장 따로 놀지만 RSI 30에서 반등하지 않고 더 빠짐.
UPRO(S&P500 3배): 6개 중 5개 합격, (1) 하루당 1%만 못 넘음. 52번 승 98% +1.67% 손절 1 보유 2.0일 하루당 +0.82%, 2025 +1.9% 2026 +1.5%, RSI 28·32 하루당 +0.91·+0.83%, 통장 +692%/-36%, 아무 때 산 것 한 번 +0.36%(95% +0.99%, 좋은 비율 0%), 아무 때 통장 +606%(90% +666%, 좋은 비율 3%). 겹침 65%, 속슬과 상관 0.79, 2년 그냥 보유 +35%."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/rsi/validate"); from tqqq_luck import *
if __name__ == "__main__":
    k = sys.argv[2]; O = {}
    for fl in ("pairs", "pairs2", "pairs3"): O.update(pd.read_pickle(f"{SP}/bb/{fl}.pkl")[1])
    z = O[(k, "h")]; pk = P(z); T1, _, _, C0, _ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); C = {"SOXL": C0["SOXL"], "TQQQ": pd.Series(z.c.values, z.index + pd.Timedelta("1h"))}; W = [(min(u[3] for u in v), max(u[4] for u in v)) for v in T1.values()]; g = np.random.default_rng(31)
    X = trades(pk, pk.r, pk.c, pk.o); o = np.array([any(a <= e and b >= d for a, b in W) for d, e in zip(X.d, X.e)]); sx = O[("SOXL", "d")].c.pct_change(); kc = O[(k, "d")].c.pct_change(); print(f"## {k}: {f(X)} | 속슬과 겹침 {o.mean():.0%} | 2년 그냥 보유 {z.c.iloc[-1] / z.c.iloc[0] - 1:+.0%} | 속슬과 하루 상관 {kc['2025':].corr(sx['2025':]):.2f}")
    for b in (28, 32): print(f"   1차 RSI {b}: {f(trades(pk, pk.r, pk.c, pk.o, buy=b))}")
    e, dd, used, cut, T = acct(T1, X, C); print(f"   통장 속슬 + {k}: {e:+.0%} 낙폭 {dd:.0%} | {k} {used}번 산 것 중 갈아탄 것 {cut}번 | 월 {(43 + used) / 24:.1f}번")
    ok = np.flatnonzero(pk.h & (pk.e >= pd.Timestamp("2024-12-30")) & (pk.e <= pd.Timestamp("2026-11-24"))); M, A = [], []
    for _ in range(30): R = at(pk, pk.r, pk.c, pk.o, g.choice(ok, len(X), replace=False)); M.append(R.r.mean()); A.append(acct(T1, R, C)[0])
    M, A = np.array(M), np.array(A); print(f"   아무 때 산 것 한 번 중간 {np.median(M):+.2%} 95% {np.quantile(M, .95):+.2%} 신호보다 좋은 비율 {(M >= X.r.mean()).mean():.0%} | 아무 때 통장 중간 {np.median(A):+.0%} 90% {np.quantile(A, .9):+.0%} 신호보다 좋은 비율 {(A >= e).mean():.0%}")
