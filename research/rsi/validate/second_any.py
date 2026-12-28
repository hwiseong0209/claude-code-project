"""12/28 사용자: "코루까지 섞으면 수익률이 좋다는 말, 이거 끼워맞추기야?" KORU는 여러 후보(TQQQ·금·GDXU 등) 중 가장 좋아서 골랐으니, 다른 3배 상품 19개에도 똑같이(전략 1 규칙, 속슬 먼저 갈아타기, 최근 2년) 해 봄.
판정(결과 보기 전): 19개 중 13개(2/3) 이상이 통장을 속슬만(+618%)보다 좋게 하면 '속슬이 쉬는 틈에 3배 상품을 사는 것' 자체가 통하는 것이고 KORU는 그중 하나. 7개 이하면 KORU가 운 좋게 맞은 것일 가능성이 큼. 사이면 '확실하지 않음'.
결과: 확실하지 않음(19개 중 8개만 +618%보다 좋음). GUSH +913% CURE +720% TQQQ +710% UPRO +692% ERX +686% TECL +648% WANT +645% DPST +638% FAS +611% NAIL +594% LABU +571% MIDU +561% UTSL +560% UDOW +535% DFEN +532% EDC +491% NUGT +484% TNA +455% YINN +332%. 가운데 값 +594%(속슬만보다 조금 나쁨). GUSH는 혼자 한 번 평균 -0.02%인데 통장 +913%(속슬이 쉬는 틈에 걸린 26번이 우연히 +1.35%, 자료 이상 없음) -> 통장 숫자는 어느 거래가 빈 틈에 걸리느냐에 크게 흔들림. KORU +923%는 20개 중 1등을 고른 것이라 기대치로 쓰면 안 됨."""
import sys, os, io, contextlib; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()): from tqqq import *
from stop_common import U20
if __name__ == "__main__":
    O = {}
    for fl in ("pairs", "pairs2"): O.update(pd.read_pickle(f"{SP}/bb/{fl}.pkl")[1])
    T1, _, _, C0, _ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); ks = sys.argv[2].split(",")
    for k in ks:
        z = O[(k, "h")]; pk = P(z); X = trades(pk, pk.r, pk.c, pk.o); e, dd, used, cut, T = acct(T1, X, {"SOXL": C0["SOXL"], "TQQQ": pd.Series(z.c.values, z.index + pd.Timedelta("1h"))}); print(f"{k}\t{e:+.0%}\t{dd:.0%}\t{len(X)}번 {X.r.mean():+.2%}\t산 것 {used} 갈아탐 {cut}", flush=True)
