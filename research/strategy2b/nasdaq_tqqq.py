"""12/28 사용자: "나스닥도 rsi30이하로 찍히면 tq풀매수 작전 들어갈거야".
신호는 QQQ(나스닥100 본주) 240분봉 RSI(14), 봉은 속슬과 같이 뉴욕 0시부터 4시간(core.P). 매매는 TQQQ 전액(2차 없음), 신호 봉이 끝난 시각의 TQQQ 1시간봉 시가에 삼.
매도 = QQQ 봉이 RSI 40 이상으로 끝나고 TQQQ가 산 값보다 수수료 빼고 이익이면 다음 TQQQ 1시간봉 시가. 손절 = TQQQ 1시간봉 종가가 산 값 -20% 이하. 비용 0.2%. (kospi_koru.kk 그대로)
합격(결과 보기 전, 코스피와 같음): (1) 보유 하루당 +1% 이상 (2) 2025·2026 모두 플러스 (3) QQQ RSI 28·32도 하루당 플러스 (4) 통장이 속슬>KORU>UPRO(+944%)보다 좋고 낙폭 3%p 넘게 안 깊어짐 (5) 아무 봉에서 같은 방식으로 산 것 30번보다 한 번 평균이 95% 위. 20번 안 되면 '확실하지 않음'.
결과: 41번 승 80% 평균 +0.30% 손절 4 보유 3.7일 하루당 +0.08% | 2025 -0.3%(20) 2026 +0.8%(21) | RSI 28 +0.67%/일, 32 +0.07%/일 | 아무 봉 중간 -0.59% 95% +0.72%(신호보다 좋은 비율 17%) -> (1)(2)(5) 불합격. TQQQ 자기 RSI(tqqq.py, 하루당 +0.77%)보다도 나쁨."""
import sys, os, io, contextlib; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/rsi/validate", os.path.dirname(os.path.abspath(__file__))]
with contextlib.redirect_stdout(io.StringIO()): from tqqq import *
from core import P as CP; from kospi_koru import kk; from many_pri import macct
if __name__ == "__main__":
    O = {}
    for fl in ("pairs", "pairs2"): O.update(pd.read_pickle(f"{SP}/bb/{fl}.pkl")[1])
    kp = CP(O[("QQQ", "h")]); ts = pd.DatetimeIndex(kp.e); z = O[("TQQQ", "h")]; X = kk(kp, z, ts=ts); print(f"## QQQ 신호 -> TQQQ 전액: {f(X)}"); print("   거래", [(f"{a:%y-%m-%d %H시}", f"{b:+.1%}", w) for a, b, w in zip(X.d, X.r, X.w)])
    for b in (28, 32): print(f"   QQQ RSI {b}: {f(kk(kp, z, buy=b, ts=ts))}")
    g = np.random.default_rng(47); ok = np.flatnonzero(kp.h & (kp.t >= max(pd.Timestamp("2024-12-24"), z.index[0])) & (kp.t <= pd.Timestamp("2026-11-24"))); M = np.array([kk(kp, z, ent=sorted(g.choice(ok, max(len(X), 1), replace=False)), ts=ts).r.mean() for _ in range(30)]); print(f"   아무 봉 산 것 한 번 중간 {np.median(M):+.2%} 95% {np.quantile(M, .95):+.2%} 신호보다 좋은 비율 {(M >= X.r.mean()).mean():.0%}")
    pd.to_pickle(X, f"{SP}/nq_tqqq.pkl")
