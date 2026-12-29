"""all6.py와 같되 KORU·UPRO·QQQ·TQQQ를 폴리곤 15분봉(뉴욕 4-20시만)으로. 12/28 발견: 야후 1시간봉은 9:30 시작이라 8-12시 봉의 마지막 1시간봉(11:30)이 12:30에 끝나
4시간봉 종가가 30분 늦음. 봇은 1분봉으로 12:00에 끊으므로 15분봉이 봇과 같은 봉. (속슬은 원래 공식 거래 그대로, 코스피·코스닥은 한국 1시간봉이 09·10…15시라 맞음)
결과(15분봉): KORU 34번 승 82% +3.55% 손절 6 하루당 +1.88%(1시간봉 +4.51% 손절 4), 아무 때 95% +1.40%, RSI 28 +1.81%/일 32 +0.86%/일. UPRO 50번 +1.70% 하루당 +0.87%(거의 같음). ★코스피->KORU 6번 +5.20%(같음).
★나스닥->TQQQ 43번 승 91% +1.90% 손절 3 하루당 +0.73% 2025 +2.1% 2026 +1.7%(1시간봉 +0.30%는 봉 어긋남 탓), 아무 봉 95% +1.68%(좋은 비율 7%), QQQ RSI 28 +0.42%/일 32 +0.89%/일 -> 하루당 1%만 못 넘고 나머지 통과.
한 번 평균 순서(사용자 규칙): ★코스닥 +8.54% > 속슬 +5.36% > ★코스피->KORU +5.20% > KORU +3.55% > ★나스닥->TQQQ +1.90% > UPRO +1.70%. 통장 2년 +712%/-36% 가장 나쁜 달 -23.2%, 2026 +280%/-36%. (1시간봉으로 정했던 순서는 15분봉에서 +696%/-30%)"""
import sys, os, io, contextlib; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/rsi/validate", os.path.dirname(os.path.abspath(__file__))]
with contextlib.redirect_stdout(io.StringIO()): import tqqq as TQ, tqqq_luck as TL; from tqqq import *
from kosdaq import KP, NY; from kospi_koru import kk; from many_pri import macct; from all6 import N, load as load_h
Q = pd.Timedelta("15min")
def m15(k):
    z = pd.read_pickle(f"{SP}/pg/m15.pkl")[(k, "m15")]; return z[(z.index.hour >= 4) & (z.index.hour < 20)]
def load():
    TR, C = load_h(); Z = {k: m15(k) for k in ("KORU", "UPRO", "QQQ", "TQQQ")}
    for k in ("KORU", "UPRO"): p = P(Z[k]); TR[k] = trades(p, p.r, p.c, p.o)
    TR["KK"] = kk(KP(load_h.__globals__["pd"].read_pickle(f"{SP}/bb/pairs5.pkl")[1][("^KS11", "h")]), Z["KORU"], bl=Q); pq = P(Z["QQQ"]); TR["NQ"] = kk(pq, Z["TQQQ"], ts=pd.DatetimeIndex(pq.e), bl=Q)
    for k, s in (("KORU", "KORU"), ("UPRO", "UPRO"), ("KK", "KORU"), ("NQ", "TQQQ")): C[k] = pd.Series(Z[s].c.values, Z[s].index + Q)
    return TR, C
if __name__ == "__main__":
    TH, CH = load_h(); TR, C = load()
    for k in ("KORU", "UPRO", "KK", "NQ"): print(f"{N[k]}: 1시간봉 {f(TH[k])}\n   15분봉 {f(TR[k])}")
    A = {k: TR[k].r.mean() for k in N}; L = sorted(A, key=lambda k: -A[k]); print("한 번 평균 순서(15분봉):", [(N[k], f"{A[k]:+.2%}") for k in L])
    L0 = ["KQ", "KK", "SOXL", "KORU", "UPRO", "NQ"]
    for n, LL in (("정한 순서", L0), ("15분봉 평균 순서", L)):
        for t0 in ("2024-12-24", "2026-01-01"):
            e, dd, used, cut, v = macct({k: TR[k] for k in LL}, C, {k: i for i, k in enumerate(LL)}, t0); m = v.resample("ME").last().pct_change().dropna(); m = m[m.index <= "2026-12-31"]
            print(n, t0[:4], f"{e:+.0%} 낙폭 {dd:.0%} 나쁜 달 {m.min():+.1%} 손해 달 {(m < -.001).sum()}/{len(m)} | 산 것", {N[k]: x for k, x in used.items()}, "갈아탐", cut)
