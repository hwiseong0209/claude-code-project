"""12/29: 한국 신호(★코스닥, ★코스피->KORU)를 오후 봉 종가 고친 자료(kosdaq.kp2)로 다시. 미국은 all6m(15분봉). 합격 기준은 kosdaq.py / kospi_koru.py 그대로.
결과: ★코스닥 11번 승 100% +7.09% 손절 0 보유 4.0일 하루당 +1.76% 2025 +1.3%(3) 2026 +9.2%(8), RSI 28 +1.67%/일 32 +1.95%/일, 아무 때 95% +1.94%(좋은 비율 0%) -> 통과(11번뿐 '확실하지 않음').
★코스피->KORU 5번 승 60% +3.21% 손절 2 하루당 +0.83% 2025 -22.3%(1), RSI 28 -11.19%(3번) 32 +8.17% -> 불합격(이웃 엇갈림, 5번뿐).
순서(한 번 평균): ★코스닥 +7.09% > 속슬 +5.36% > KORU +3.55% > ★코스피->KORU +3.21% > ★나스닥->TQQQ +1.90% > UPRO +1.70%. 통장 2년 +668%/-34% 가장 나쁜 달 -20.9% 손해 달 2/24 월 3.8번, 2026 +257%/-34% 월 5.1번. (속슬만 2년 +618%/-36%, 2026 +204%/-26%; QQQ 보유 2년 +30%/-23%, 단순 250일선 3배 -25%/-54%)"""
import sys, os, io, contextlib; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/rsi/validate", os.path.dirname(os.path.abspath(__file__))]
with contextlib.redirect_stdout(io.StringIO()): import tqqq as TQ, tqqq_luck as TL; from tqqq import *; from tqqq_luck import at
from kosdaq import kp2, NY; from kospi_koru import kk; from many_pri import macct; from all6 import N; import all6m
def load():
    TR, C = all6m.load(); Y = pd.read_pickle(f"{SP}/bb/pairs5.pkl")[1]; Y.update(pd.read_pickle(f"{SP}/bb/pairs4.pkl")[1])
    TR["KK"] = kk(kp2(Y[("^KS11", "h")], Y[("^KS11", "d")]), all6m.m15("KORU"), bl=all6m.Q)
    pk = kp2(Y[("233740.KS", "h")], Y[("233740.KS", "d")]); TQ.FEE = TL.FEE = .0023; X = trades(pk, pk.r, pk.c, pk.o); TQ.FEE = TL.FEE = .002
    TR["KQ"] = X.assign(d=NY(X.d), e=NY(X.e), legs=[[(NY([a])[0], NY([b])[0], r, p) for a, b, r, p in l] for l in X.legs]); return TR, C, pk, Y
if __name__ == "__main__":
    T0, _ = all6m.load(); TR, C, pk, Y = load()
    for k in ("KQ", "KK"): print(f"{N[k]}: 전 {f(T0[k])}\n   고친 뒤 {f(TR[k])}")
    TQ.FEE = TL.FEE = .0023
    for b in (28, 32): print(f"   ★코스닥 RSI {b}: {f(trades(pk, pk.r, pk.c, pk.o, buy=b))}")
    g = np.random.default_rng(59); ok = np.flatnonzero((pk.e >= pd.Timestamp("2024-12-24")) & (pk.e <= pd.Timestamp("2026-11-24"))); M = np.array([at(pk, pk.r, pk.c, pk.o, g.choice(ok, len(TR["KQ"]), replace=False)).r.mean() for _ in range(30)]); TQ.FEE = TL.FEE = .002
    print(f"   ★코스닥 아무 때 중간 {np.median(M):+.2%} 95% {np.quantile(M, .95):+.2%} 신호보다 좋은 비율 {(M >= TR['KQ'].r.mean()).mean():.0%}")
    kp = kp2(Y[("^KS11", "h")], Y[("^KS11", "d")]); z = all6m.m15("KORU")
    for b in (28, 32): print(f"   ★코스피 RSI {b}: {f(kk(kp, z, buy=b, bl=all6m.Q))}")
    A = {k: TR[k].r.mean() for k in N}; L = sorted(A, key=lambda k: -A[k]); print("한 번 평균 순서:", [(N[k], f"{A[k]:+.2%}", len(TR[k])) for k in L])
    for t0 in ("2024-12-24", "2026-01-01"):
        e, dd, used, cut, v = macct({k: TR[k] for k in L}, C, {k: i for i, k in enumerate(L)}, t0); m = v.resample("ME").last().pct_change().dropna(); m = m[m.index <= "2026-12-31"]
        print(t0[:4], f"{e:+.0%} 낙폭 {dd:.0%} 나쁜 달 {m.min():+.1%} 손해 달 {(m < -.001).sum()}/{len(m)} 쉰 달 {(m.abs() <= .001).sum()} | 산 것", {N[k]: x for k, x in used.items()}, "갈아탐", cut, f"월 {sum(used.values()) / len(m):.1f}번")
