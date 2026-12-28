"""12/28 사용자: "그렇다면 코루로 가야되나" -> 전략 1 규칙을 그대로 KORU(한국 3배, 미국 상장)에. KORU 자기 4시간봉 RSI, 1시간봉(2024-12-30~)으로 4시간봉을 만듦, 비용 0.2%. 통장은 tqqq.py와 같음(속슬이 먼저, 빈 때만 KORU, 속슬 1차가 오면 KORU를 팔고 갈아탐).
합격(tqqq.py·tqqq_luck.py와 같은 기준, 결과 보기 전): (1) 보유 하루당 +1% 이상 (2) 2025·2026 모두 플러스 (3) 1차 RSI 28·32도 하루당 플러스 (4) 통장이 전략 1만보다 +50%p 이상, 최대 낙폭 3%p 넘게 안 깊어짐 (5) 아무 때 산 것(같은 매도 규칙) 40번보다 한 번 평균이 95% 위 (6) 통장이 아무 때 산 통장 40번의 90% 위.
결과: 여섯 개 모두 합격. 33번 승 88% +4.51% 보유 2.3일 하루당 +1.96%, 2025 +3.1% 2026 +5.9%, RSI 28·32 하루당 +2.46·+2.18%, 통장 +923%/-38%(전략 1만 +618%/-36%), 아무 때 산 KORU 한 번 +0.57%(95% +1.82%), 아무 때 통장 +648%(90% +816%). 겹침 73%, 산 것 19번 중 10번은 갈아타느라 팖. KORU 그냥 보유 2년 +240%(한국장 강세)."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from tqqq_luck import *
if __name__ == "__main__":
    O = {}
    for fl in ("pairs", "pairs2"): O.update(pd.read_pickle(f"{SP}/bb/{fl}.pkl")[1])
    z = O[("KORU", "h")]; pk = P(z); T1, _, _, C0, _ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); C = {"SOXL": C0["SOXL"], "TQQQ": pd.Series(z.c.values, z.index + pd.Timedelta("1h"))}; W = [(min(u[3] for u in v), max(u[4] for u in v)) for v in T1.values()]; g = np.random.default_rng(22)
    e1, d1, *_ = acct(T1, trades(pk, pk.r, pk.c, pk.o).iloc[:0], C); X = trades(pk, pk.r, pk.c, pk.o); o = np.array([any(a <= e and b >= d for a, b in W) for d, e in zip(X.d, X.e)]); print(f"전략 1만 {e1:+.0%} 낙폭 {d1:.0%} | KORU 그냥 보유 {z.c.iloc[-1] / z.c.iloc[0] - 1:+.0%}\n## KORU: {f(X)} | 속슬과 겹침 {o.mean():.0%}")
    for b in (28, 32): print(f"   1차 RSI {b}: {f(trades(pk, pk.r, pk.c, pk.o, buy=b))}")
    e, dd, used, cut, T = acct(T1, X, C); o2 = T[T.st == 2]; print(f"   통장 속슬 + KORU: {e:+.0%} 낙폭 {dd:.0%} | KORU {used}번 산 것 중 갈아타느라 판 것 {cut}번, KORU 다리 평균 {o2.r.mean():+.2%} | 월 {(43 + used) / 24:.1f}번")
    ok = np.flatnonzero(pk.h & (pk.e >= pd.Timestamp("2024-12-30")) & (pk.e <= pd.Timestamp("2026-11-24"))); M, A, Dd = [], [], []
    for _ in range(40): R = at(pk, pk.r, pk.c, pk.o, g.choice(ok, len(X), replace=False)); M.append(R.r.mean()); a = acct(T1, R, C); A.append(a[0]); Dd.append(a[1])
    M, A = np.array(M), np.array(A); print(f"   아무 때 산 KORU 한 번 중간 {np.median(M):+.2%} 95% {np.quantile(M, .95):+.2%} 신호보다 좋은 비율 {(M >= X.r.mean()).mean():.0%} | 아무 때 통장 중간 {np.median(A):+.0%} 90% {np.quantile(A, .9):+.0%} 신호보다 좋은 비율 {(A >= e).mean():.0%} 낙폭 중간 {np.median(Dd):.0%}")
    print("   KORU 거래", [(f"{a:%y-%m-%d}", f"{b:+.1%}", w, "겹침" if q else "") for a, b, w, q in zip(X.d, X.r, X.w, o)])
