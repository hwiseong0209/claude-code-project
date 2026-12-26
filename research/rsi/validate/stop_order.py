"""12/26 사용자 생각: 손절을 미리 걸어 두기. 알림 손절(1분 종가 ≤ -20%, 1분 뒤 알림, 2분 뒤 체결)과 예약 손절(가격이 한 번이라도 -20%에 닿으면 바로 체결, 건너뛰면 그 분 시가, 체결 불리함 같음) 비교. 자는 시간 알림은 7시에 처리."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from early5 import *
V = pd.read_pickle(f"{SP}/x/soxl1m.pkl"); V.index = V.index.tz_localize(None) if V.index.tz is not None else V.index; lc = "l" if "l" in V else "low"; print(V.columns.tolist()); L = V[lc].reindex(zt).values; perp = pd.read_pickle(f"{SP}/x/perp.pkl"); print("perp", perp.columns.tolist())
L = np.where(np.isnan(L), np.minimum(p.zo, p.zc), L); KST = lambda t: t.tz_localize("America/New_York").tz_convert("Asia/Seoul")
def wait(t, sleep):
    if not sleep: return t
    k = KST(t); s, e = sleep; hh = k.hour + k.minute / 60
    if (s > e and (hh >= s or hh < e)) or (s < e and s <= hh < e): return (k.normalize() + pd.Timedelta(days=1 if hh >= e else 0, hours=e)).tz_convert("America/New_York").tz_localize(None)
    return t
def run2(order=None, sleep=None, hours=lambda t: True):
    """order=None 알림 손절, 숫자면 그 비율에 예약. hours: 예약 주문이 살아 있는 시각"""
    T = []; i = 30; armed = True; av_ = np.array([hours(t) for t in zt]) if order else None
    while i < p.n - 1:
        if p.r[i] > 30: armed = True
        if not (armed and p.h[i] and p.r[i] <= 30): i += 1; continue
        p1, r1 = p.c[i], p.r[i]; k1, f1 = fill(wait(p.e[i] + 3 * M1, sleep), 1); f2 = None; k2 = 10**9; av = p1; lim = p1 * .8; j = i; seen = False; why = "보유"; kx, fx = len(zt) - 1, p.zc[-1]
        while j + 1 < p.n:
            j += 1; a, b = p.K[j - 1], p.K[j]; w = np.where(p.zc[a:b] <= lim)[0]
            if order:
                s = p1 * (1 - order); u = np.arange(max(a, k1 + 1), b); q = u[(L[u] <= s) & av_[u]] if len(u) else u
                if len(q) and not (len(w) and a + w[0] < q[0] and False): kx = q[0]; fx = min(s, p.zo[kx]) * (1 - slip(zt[kx])); why = "예약손절"; break
            elif len(w): kx, fx = fill(wait(zt[a + w[0]] + 3 * M1, sleep), -1); why = "손절"; break
            if p.h[j] and p.r[j] >= 40 and p.c[j] / av - 1 - FEE > 0: kx, fx = fill(wait(p.e[j] + 3 * M1, sleep), -1); why = "매도"; break
            if p.h[j] and not seen:
                if p.c[j] < p.o[j] and p.r[j] <= 26 and p.r[j] < r1 and p.c[j] < p1: k2, f2 = fill(wait(p.e[j] + 3 * M1, sleep), 1); av = 2 / (1 / p1 + 1 / p.c[j])
                seen = True
        v = (.5 * (fx / f1 - 1 - FEE) if kx > k1 else 0) + (.5 * (fx / f2 - 1 - FEE) if f2 and kx > k2 else 0); T.append((p.e[i], v, why, zt[kx], fx / p1 - 1)); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T, columns="d r why x px".split())
def show2(n, t): k = t.why.str.contains("손절"); print(f"{n:34s}", st(t.r), f"| 손절 {int(k.sum())}번 판 가격(1차 대비)", [f"{v:+.1%}" for v in t.px[k]])
reg = lambda t: t.weekday() < 5 and 570 <= t.hour * 60 + t.minute < 960; ext = lambda t: t.weekday() < 5 and 240 <= t.hour * 60 + t.minute < 1200
if __name__ == "__main__":
    A = run2(); show2("알림 손절 (깨어 있음)", A)
    for n, h in (("하루 종일 유효", lambda t: True), ("프리~애프터 유효", ext), ("정규장만 유효", reg)): show2(f"예약 -20%, {n}", run2(.2, None, h))
    S = (0.5, 7); show2("0:30~7시 잠, 알림 손절", run2(None, S))
    for n, h in (("하루 종일 유효", lambda t: True), ("프리~애프터 유효", ext), ("정규장만 유효", reg)): show2(f"0:30~7시 잠, 예약 -20%, {n}", run2(.2, S, h))
    for o in (.18, .19, .21, .22, .25): show2(f"예약 -{o:.0%} 하루 종일", run2(o))
    B = run2(.2); print("예약 손절된 것", [(str(d)[2:13], str(x)[5:16], f"{v:+.1%}", w) for d, x, v, w in zip(B.d, B.x, B.r, B.why) if "손절" in w]); print("알림 손절된 것", [(str(d)[2:13], str(x)[5:16], f"{v:+.1%}") for d, x, v, w in zip(A.d, A.x, A.r, A.why) if "손절" in w])
