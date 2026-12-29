"""12/28 사용자: "코스닥 레버리지 150이 rsi30 이하로 내려왔을때도 똑같이 하는 조건으로 해". KODEX 코스닥150레버리지(233740, 2배, 한국 상장). (사용자는 예전에 '국장은 안 한다'고 했으나 이번에 직접 요청.)
전략 1 규칙 그대로, 자기 240분봉 RSI. 봉은 한국 시각 09-13시, 13-15:30(야후 1시간봉 09~15시), 장 없는 시간 봉 없음. 비용 0.23%(국내 주식 기준). 최근 2년(2024-12-24~).
합격(koru.py와 같은 기준, 결과 보기 전): (1) 보유 하루당 +1% 이상 (2) 2025·2026 모두 플러스 (3) 1차 RSI 28·32도 하루당 플러스 (4) 통장(속슬>KORU>UPRO>코스닥, 갈아타기)이 셋만(+944%)보다 좋고 낙폭 3%p 넘게 안 깊어짐 (5) 아무 때 산 것 30번보다 한 번 평균이 95% 위.
결과: 13번 승 100% 평균 +8.54% 손절 0 보유 3.5일 하루당 +2.42% | 2025 +2.8%(3) 2026 +10.3%(10) | RSI 28 하루당 +1.89%, 32 +0.76%(2025 -3.2%) | 아무 때 95% +2.49% | 통장 속슬>KORU>UPRO>코스닥 +883%/-38%(셋만 +944%보다 나쁨, 3번만 삼), 속슬>코스닥 +807%/-36%. 5개 중 4개 통과, 13번뿐이라 '확실하지 않음'. 2년 그냥 보유 -33%."""
import sys, os, io, contextlib; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/rsi/validate")
with contextlib.redirect_stdout(io.StringIO()): import tqqq as TQ, tqqq_luck as TL; from tqqq_luck import *
from core import wilder; from many_pri import macct
class KP:
    def __init__(s, z, n=14):
        t = z.index; k = (t - pd.Timedelta(hours=1)).floor("4h") + pd.Timedelta(hours=1); g = z.groupby(k); b = pd.DataFrame({"o": g.o.first(), "c": g.c.last()}); s.h = np.ones(len(b), bool); s.c = b.c.values; s.o = b.o.values; s.t = b.index
        s.e = b.index + pd.Timedelta(hours=4); s.zt = t.values; s.zc = z.c.values; s.zo = z.o.values; s.K = np.searchsorted(s.zt, s.e.values); s.r = wilder(s.c, n); s.n = len(s.c)
NY = lambda x: pd.DatetimeIndex(x).tz_localize("Asia/Seoul").tz_convert("America/New_York").tz_localize(None)
if __name__ == "__main__":
    O = {}
    for fl in ("pairs", "pairs2", "pairs4"): O.update(pd.read_pickle(f"{SP}/bb/{fl}.pkl")[1])
    z = O[("233740.KS", "h")]; pk = KP(z); TQ.FEE = TL.FEE = .0023
    X = trades(pk, pk.r, pk.c, pk.o); print(f"## 코스닥150 레버리지: {f(X)} | 2년 그냥 보유 {z.c.iloc[-1] / z.c[:'2024-12-24'].iloc[-1] - 1:+.0%}")
    for b in (28, 32): print(f"   1차 RSI {b}: {f(trades(pk, pk.r, pk.c, pk.o, buy=b))}")
    g = np.random.default_rng(41); ok = np.flatnonzero((pk.e >= pd.Timestamp("2024-12-24")) & (pk.e <= pd.Timestamp("2026-11-24"))); M = np.array([at(pk, pk.r, pk.c, pk.o, g.choice(ok, len(X), replace=False)).r.mean() for _ in range(30)]); print(f"   아무 때 산 것 한 번 중간 {np.median(M):+.2%} 95% {np.quantile(M, .95):+.2%} 신호보다 좋은 비율 {(M >= X.r.mean()).mean():.0%}")
    TQ.FEE = TL.FEE = .002; Xn = X.assign(d=NY(X.d), e=NY(X.e), legs=[[(NY([a])[0], NY([b])[0], r, p) for a, b, r, p in l] for l in X.legs])
    R = pd.read_pickle(f"{SP}/stop_trend.pkl"); TR = {k: R[k][0] for k in ("SOXL", "KORU", "UPRO")}; TR["KQ"] = Xn; C0 = pd.read_pickle(f"{SP}/bb/alt3.pkl")[3]
    C = {"SOXL": C0["SOXL"], **{k: pd.Series(O[(k, "h")].c.values, O[(k, "h")].index + pd.Timedelta("1h")) for k in ("KORU", "UPRO")}, "KQ": pd.Series(z.c.values, NY(z.index + pd.Timedelta("1h")))}
    for n, L in (("속슬>KORU>UPRO", ["SOXL", "KORU", "UPRO"]), ("속슬>KORU>UPRO>코스닥", ["SOXL", "KORU", "UPRO", "KQ"]), ("속슬>코스닥", ["SOXL", "KQ"])):
        e, dd, used, cut, v = macct({k: TR[k] for k in L}, C, {k: i for i, k in enumerate(L)}); m = v.resample("ME").last().pct_change().dropna(); print(f"   통장 {n}: {e:+.0%} 낙폭 {dd:.0%} 가장 나쁜 달 {m.min():+.1%} | 산 것 {used} 갈아탐 {cut}")
def kp2(z, d):
    """KP와 같되 오후 봉(13시~15:30) 종가를 그날 공식 종가(야후 일봉)로. 12/29 발견: 야후 1시간봉의 15시 종가는 15:30 동시호가 종가와 자주 다름(최대 1.2%, 네이버 1분봉과 비교)."""
    p = KP(z); dc = d.c.copy(); dc.index = pd.DatetimeIndex(dc.index).normalize(); m = np.array([t.hour == 13 for t in p.t]); day = pd.DatetimeIndex(p.t).normalize()
    v = dc.reindex(day).values; fix = m & ~np.isnan(v); p.c = np.where(fix, v, p.c); p.r = wilder(p.c, 14); p.fixed = int(fix.sum()); return p
