"""12/28 여섯 신호를 한 통장에(속슬·KORU·UPRO는 전략 1 자기 RSI, ★코스피 지수 RSI->KORU 전액, ★코스닥150레버리지 자기 RSI, ★QQQ RSI->TQQQ 전액).
사용자 "평균 수익률이 높은걸로": 우선순위 = 각 신호의 최근 2년 한 번 평균 수익(높은 것 먼저). 갈아타기 규칙은 many_pri.macct 그대로.
결과: 순서 ★코스닥 +8.54%(13번) > ★코스피->KORU +5.37%(6) > 속슬 +5.36%(43) > KORU +4.51%(33) > UPRO +1.67%(52) > ★나스닥->TQQQ +0.30%(41). 코스피와 속슬은 0.01%p 차이라 사실상 같음.
통장 2년 +932%/-29% 가장 나쁜 달 -19.0% 손해 본 달 3/24 쉰 달 2 월 3.8번 갈아탐 32. 2026 +370%/-29%. (비교 2년 QQQ +30%/-23%, 단순 250일선 3배 -25%/-54%)"""
import sys, os, io, contextlib; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/rsi/validate", os.path.dirname(os.path.abspath(__file__))]
with contextlib.redirect_stdout(io.StringIO()): import tqqq as TQ, tqqq_luck as TL; from tqqq import *
from kosdaq import KP, NY; from kospi_koru import kk; from many_pri import macct
N = {"KK": "★코스피→KORU", "NQ": "★나스닥→TQQQ", "KQ": "★코스닥", "SOXL": "속슬", "KORU": "KORU", "UPRO": "UPRO"}
def load():
    O = {}
    for fl in ("pairs", "pairs2", "pairs4", "pairs5"): O.update(pd.read_pickle(f"{SP}/bb/{fl}.pkl")[1])
    R = pd.read_pickle(f"{SP}/stop_trend.pkl"); TR = {k: R[k][0] for k in ("SOXL", "KORU", "UPRO")}; C0 = pd.read_pickle(f"{SP}/bb/alt3.pkl")[3]
    hc = lambda k: pd.Series(O[(k, "h")].c.values, O[(k, "h")].index + pd.Timedelta("1h"))
    TR["KK"] = kk(KP(O[("^KS11", "h")]), O[("KORU", "h")]); TR["NQ"] = kk(P(O[("QQQ", "h")]), O[("TQQQ", "h")], ts=pd.DatetimeIndex(P(O[("QQQ", "h")]).e))
    zq = O[("233740.KS", "h")]; pk = KP(zq); TQ.FEE = TL.FEE = .0023; X = trades(pk, pk.r, pk.c, pk.o); TQ.FEE = TL.FEE = .002
    TR["KQ"] = X.assign(d=NY(X.d), e=NY(X.e), legs=[[(NY([a])[0], NY([b])[0], r, p) for a, b, r, p in l] for l in X.legs])
    C = {"SOXL": C0["SOXL"], "KORU": hc("KORU"), "UPRO": hc("UPRO"), "KK": hc("KORU"), "NQ": hc("TQQQ"), "KQ": pd.Series(zq.c.values, NY(zq.index + pd.Timedelta("1h")))}
    return TR, C
if __name__ == "__main__":
    TR, C = load(); A = {k: (TR[k].r.mean(), len(TR[k]), (TR[k].r > 0).mean()) for k in N}; L = sorted(A, key=lambda k: -A[k][0])
    print("한 번 평균 순서:", [(N[k], f"{A[k][0]:+.2%}", A[k][1], f"승 {A[k][2]:.0%}") for k in L])
    for t0 in ("2024-12-24", "2026-01-01"):
        e, dd, used, cut, v = macct({k: TR[k] for k in L}, C, {k: i for i, k in enumerate(L)}, t0); m = v.resample("ME").last().pct_change().dropna(); m = m[m.index <= "2026-12-31"]
        print(t0[:4], f"{e:+.0%} 낙폭 {dd:.0%} 나쁜 달 {m.min():+.1%} 손해 본 달 {(m < -.001).sum()}/{len(m)} 쉰 달 {(m.abs() <= .001).sum()} | 산 것", {N[k]: n for k, n in used.items()}, "갈아탐", cut, f"월 {sum(used.values()) / len(m):.1f}번")
