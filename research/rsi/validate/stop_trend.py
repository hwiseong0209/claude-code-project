"""stop_common.py에서 고른 규칙 하나: 1차 봉 가격이 전날까지 200일 평균(일봉 종가)보다 40% 넘게 아래면 사지 않음(신호는 살아 있어 다음 봉에서 다시 봄). 이웃 30%·50%. 합격 기준은 stop_common.py에 미리 적은 것.
결과: 불합격(5개 중 (1)(2)(3)(4) 탈락). 안 본 20개 한 번 평균 지금 +1.24% -> 30% +0.88%, 40% +0.90%, 50% +1.11%, 손절 51 -> 44~49. 속슬 40%: 손절 4 -> 1이지만 이긴 거래 11번도 빠져 통장 +618%/-36% -> +222%/-26%(30% +199%, 50% +224%). 손절과 가장 큰 반등(25-04-08 등)이 같은 폭락 구간에서 나옴. 미리 정한 대로 다른 특징으로 다시 하지 않음. 시간봉/일봉 차이 큰 것은 폭락·급등 날의 하루 안 움직임(분할 아님)."""
import sys, os, io, contextlib, inspect; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()): import tqqq as TQ; from tqqq import *
from stop_common import U20
src = inspect.getsource(TQ.trades).replace("def trades(pt, rr, cc, oo, buy=30):", "def trades2(pt, rr, cc, oo, ok, buy=30):").replace("rr[i] <= buy): i += 1", "rr[i] <= buy and ok[i]): i += 1"); assert "ok[i]" in src; exec(src, TQ.__dict__); trades2 = TQ.trades2
def okf(pt, d, th):
    dm = d.c.rolling(200).mean().values; ix = np.searchsorted(d.index.values, pd.DatetimeIndex(pt.e).normalize().values, side="left") - 1; ma = np.where(ix >= 0, dm[np.maximum(ix, 0)], np.nan); return ~(pt.c / ma - 1 < -th)
T = lambda x: ((x.e - x.d).dt.total_seconds() / 86400).mean()
if __name__ == "__main__":
    O = {}
    for fl in ("pairs", "pairs2"): O.update(pd.read_pickle(f"{SP}/bb/{fl}.pkl")[1])
    TH = (.3, .4, .5); R = {}; chk = {}
    for k in ["SOXL"] + U20:
        z = pd.read_pickle(f"{SP}/x/J.pkl") if k == "SOXL" else O[(k, "h")]; pt = P(z); d = O[(k, "d")]; x0 = trades(pt, pt.r, pt.c, pt.o); R[k] = {0: x0, **{th: trades2(pt, pt.r, pt.c, pt.o, okf(pt, d, th)) for th in TH}}
        dl = d.c.reindex(pd.DatetimeIndex(pt.e).normalize()).values; chk[k] = np.nanmax(np.abs(pt.c / dl - 1))
    print("시간봉/일봉 값 차이 가장 큰 것(분할 문제 확인)", {k: round(v, 2) for k, v in chk.items() if v > .3})
    for th in (0,) + TH:
        A = pd.concat([R[k][th] for k in U20]); b = pd.concat([R[k][0] for k in U20]); ch = sum(len(R[k][th]) != len(R[k][0]) or not np.allclose(R[k][th].r.sum(), R[k][0].r.sum()) for k in U20); nw = sum(R[k][th].r.mean() >= R[k][0].r.mean() - 1e-12 for k in U20)
        print(f"안 본 20개 {'지금' if th == 0 else f'{th:.0%} 넘게 아래면 안 삼'}: {len(A)}번 승 {(A.r > 0).mean():.0%} 평균 {A.r.mean():+.2%} 손절 {(A.w == '손절').sum()} 보유 {T(A):.1f}일 하루당 {A.r.mean() / T(A):+.2%} | 바뀐 상품 {ch}개, 안 나빠진 상품 {nw}/20")
    T1, _, _, C0, _ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); C = {"SOXL": C0["SOXL"], "TQQQ": C0["SOXL"]}; E0 = R["SOXL"][0].iloc[:0]
    for th in (0,) + TH:
        x = R["SOXL"][th]; t1 = {i: [("SOXL", 0, n, a, b, r, None, 9e99, 0, p) for n, (a, b, r, p) in enumerate(l)] for i, l in enumerate(x.legs)}; e, dd, *_ = acct(t1, E0, C)
        print(f"속슬 {'지금' if th == 0 else f'{th:.0%}'}: {len(x)}번 승 {(x.r > 0).mean():.0%} 평균 {x.r.mean():+.2%} 손절 {(x.w == '손절').sum()} 하루당 {x.r.mean() / T(x):+.2%} | 통장 {e:+.0%} 낙폭 {dd:.0%} | 빠진 거래 {sorted(set(R['SOXL'][0].d.dt.strftime('%y-%m-%d')) - set(x.d.dt.strftime('%y-%m-%d')))}")
    pd.to_pickle(R, f"{SP}/stop_trend.pkl")
