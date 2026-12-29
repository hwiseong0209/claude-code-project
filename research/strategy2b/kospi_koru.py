"""12/28 사용자: "코스피 지수도 rsi전략을 쓰되 그때는 코루 풀매수 느낌으로 갈거야 속슬대신 코루에 투자할거야".
신호는 코스피 지수(^KS11) 240분봉(한국 09-13시, 13-15:30, kosdaq.py의 KP) RSI, 매매는 KORU(한국 3배, 미국 상장).
1차 = 코스피 RSI 30 이하로 봉이 끝나면 KORU를 전액(2차 없음), 신호 뒤 KORU 첫 1시간봉 시가에 삼(대개 미국 장전 4시=한국 18시).
매도 = 코스피 봉이 RSI 40 이상으로 끝나고 그때 KORU 마지막 가격이 산 값보다 수수료 빼고 이익이면, 다음 KORU 1시간봉 시가에 팖. 손절 = KORU 1시간봉 종가가 산 값 -20% 이하면 그 종가. 손절 뒤에는 RSI가 30 위로 갔다 와야 다시. 비용 0.2%.
우선순위(사용자 "속슬대신"): 코스피 신호 KORU > 속슬 > KORU(자기 RSI) > UPRO, 갈아타기.
합격(결과 보기 전, 모두): (1) 보유 하루당 +1% 이상 (2) 2025·2026 모두 플러스 (3) 코스피 RSI 28·32도 하루당 플러스 (4) 통장이 속슬>KORU>UPRO(+944%)보다 좋고 낙폭 3%p 넘게 안 깊어짐 (5) 코스피 아무 봉에서 같은 방식으로 산 것 30번보다 한 번 평균이 95% 위. 20번 안 되면 '확실하지 않음'.
결과(KORU 자료 시작 전 가짜 6번 고친 뒤): 6번 승 67% 평균 +5.37% 손절 2(25-03-31 -22.4%, 26-10-12 -21.4%) 보유 4.9일 하루당 +1.10% | 2025 -7.0%(2) 2026 +11.5%(4) | RSI 28 +0.87%/일, 32 +1.57%/일 | 아무 봉 95% +5.24%(신호보다 좋은 비율 7%) | 통장 코스피KORU>속슬>KORU>UPRO +1378%/-36% 가장 나쁜 달 -13.1%, 속슬 다음에 두면 +858%. 2025 손해로 (2) 불합격, 6번뿐이고 +41% 한 번(26-07-29) 빼면 평균 -1.8% -> '확실하지 않음'."""
import sys, os, io, contextlib; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/rsi/validate", os.path.dirname(os.path.abspath(__file__))]
with contextlib.redirect_stdout(io.StringIO()): from tqqq import *
from kosdaq import KP, NY; from many_pri import macct
def kk(kp, z, buy=30, sell=40, ent=None, ts=None, bl=pd.Timedelta("1h")):   # bl = z 한 봉 길이(1시간봉 또는 15분봉)
    if ts is None: ts = NY(kp.t + pd.Timedelta(hours=4)); ts = pd.DatetimeIndex([min(t, NY([b + pd.Timedelta(hours=2, minutes=30)])[0]) if b.hour == 13 else t for t, b in zip(ts, kp.t)])
    hh = getattr(kp, "h", np.ones(kp.n, bool)); i0 = int(np.searchsorted(ts, z.index[0]))   # 매매 상품 자료가 시작되기 전 신호는 버림(12/28 고침: 전엔 첫 봉에 몰려 6번이 가짜로 잡힘)
    zs, zo, zc = z.index.values, z.o.values, z.c.values; ze = z.index + bl; T = []; arm = True; i = max(30, i0); n = kp.n; r = kp.r; E = list(ent) if ent is not None else None
    while i < n - 1:
        if E is not None:
            if not E: break
            i = E.pop(0)
        else:
            arm |= r[i] > buy
            if not (arm and hh[i] and r[i] <= buy): i += 1; continue
        a = np.searchsorted(zs, ts[i].to_datetime64())
        if a >= len(zs): break
        p = zo[a]; d = z.index[a]; w = "보유"; x = zc[-1]; e = ze[-1]; k = a; j = i
        while j + 1 < n:
            j += 1; b = np.searchsorted(zs, (ts[j] - bl).to_datetime64(), side="right"); q = np.flatnonzero(zc[k:b] <= p * .8)
            if len(q): x = zc[k + q[0]]; e = ze[k + q[0]]; w = "손절"; break
            k = max(k, b)
            if hh[j] and r[j] >= sell:
                l = np.searchsorted(zs, (ts[j] - bl).to_datetime64(), side="right") - 1
                if zc[l] / p - 1 - FEE > 0:
                    m = np.searchsorted(zs, ts[j].to_datetime64())
                    if m < len(zs): x = zo[m]; e = z.index[m]; w = "매도"; break
        rr = x / p - 1 - FEE; T.append((d, e, rr, w, [(d, e, rr, p), (d, e, rr, p)])); arm = w == "매도" and r[j] > buy; i = j + 1
    X = pd.DataFrame(T, columns="d e r w legs".split()); return X[X.d >= "2024-12-24"].reset_index(drop=True)
if __name__ == "__main__":
    O = {}
    for fl in ("pairs", "pairs2", "pairs5"): O.update(pd.read_pickle(f"{SP}/bb/{fl}.pkl")[1])
    kp = KP(O[("^KS11", "h")]); z = O[("KORU", "h")]; X = kk(kp, z); print(f"## 코스피 신호 -> KORU 전액: {f(X)}"); print("   거래", [(f"{a:%y-%m-%d %H시}", f"{b:+.1%}", w) for a, b, w in zip(X.d, X.r, X.w)])
    for b in (28, 32): print(f"   코스피 RSI {b}: {f(kk(kp, z, buy=b))}")
    g = np.random.default_rng(43); ok = np.flatnonzero((kp.t >= max(pd.Timestamp("2024-12-24"), z.index[0])) & (kp.t <= pd.Timestamp("2026-11-24"))); M = np.array([kk(kp, z, ent=sorted(g.choice(ok, len(X), replace=False))).r.mean() for _ in range(30)]); print(f"   아무 봉 산 것 한 번 중간 {np.median(M):+.2%} 95% {np.quantile(M, .95):+.2%} 신호보다 좋은 비율 {(M >= X.r.mean()).mean():.0%}")
    R = pd.read_pickle(f"{SP}/stop_trend.pkl"); TR = {k: R[k][0] for k in ("SOXL", "KORU", "UPRO")}; TR["KK"] = X; C0 = pd.read_pickle(f"{SP}/bb/alt3.pkl")[3]; kc = pd.Series(z.c.values, z.index + pd.Timedelta("1h")); C = {"SOXL": C0["SOXL"], "KORU": kc, "KK": kc, "UPRO": pd.Series(O[("UPRO", "h")].c.values, O[("UPRO", "h")].index + pd.Timedelta("1h"))}
    for n, L in (("속슬>KORU>UPRO", ["SOXL", "KORU", "UPRO"]), ("코스피KORU>속슬>KORU>UPRO", ["KK", "SOXL", "KORU", "UPRO"]), ("속슬>코스피KORU>KORU>UPRO", ["SOXL", "KK", "KORU", "UPRO"]), ("코스피KORU>속슬", ["KK", "SOXL"])):
        e, dd, used, cut, v = macct({k: TR[k] for k in L}, C, {k: i for i, k in enumerate(L)}); m = v.resample("ME").last().pct_change().dropna(); print(f"   통장 {n}: {e:+.0%} 낙폭 {dd:.0%} 가장 나쁜 달 {m.min():+.1%} | 산 것 {used} 갈아탐 {cut}")
