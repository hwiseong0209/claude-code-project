"""속슬 RSI 규칙 검증 (12/25). 통과 기준은 결과를 보기 전에 여기 적음.
[끼워맞추기] F1 봉 시작 시각·봉 길이·RSI 길이를 바꾼 것 중 80% 이상이 플러스이고 중간값이 지금의 절반 이상. F2 같은 시기(앞뒤 15일) 안의 무작위 매수보다 좋을 확률 95% 이상(본 자료, 안 본 자료 각각).
F3 숫자 840가지에서 앞 기간 1등을 골라 뒤에 쓸 때 중간 아래로 떨어질 확률(PBO) 50% 미만, 지금 숫자가 1등이 아닐 것. F4 2010~2023 속슬(일봉 시가·종가)에서 아무 때나 산 것보다 나은 시기가 과반.
[실전] L1 5분 늦고 체결 불리해도 평균의 70% 이상 남고 앞뒤 해 모두 플러스. L2 자는 시간 신호를 아침 7시에 처리해도 플러스. L3 봉 가격에 0.3% 오차를 넣어도 95% 이상 플러스, 중간값 70% 이상. L4 봇 코드 = 시험 100%. L5 못 사는 시각 신호를 다음 거래 시각 가격으로 바꿔도 L1 유지."""
import numpy as np, pandas as pd; FEE = .002
def wilder(c, n=14):
    x = np.diff(c, prepend=c[0]); u, w = np.clip(x, 0, None), np.clip(-x, 0, None); out = np.full(len(c), np.nan); U, W = u[1:n + 1].mean(), w[1:n + 1].mean(); out[n] = 100 * U / (U + W)
    for i in range(n + 1, len(c)): U, W = (U * (n - 1) + u[i]) / n, (W * (n - 1) + w[i]) / n; out[i] = 100 * U / (U + W) if U + W else 50
    return out
class P:
    def __init__(s, z, H=4, off=0, n=14):
        t = z.index.tz_localize(None) if z.index.tz is not None else z.index; k = (t - pd.Timedelta(hours=off)).floor(f"{H}h") + pd.Timedelta(hours=off); g = z.groupby(k); b = pd.DataFrame({"o": g.o.first(), "c": g.c.last(), "lo": g.c.min()}); full = pd.date_range(b.index[0], b.index[-1], freq=f"{H}h"); wd, h = full.weekday, full.hour; nt = ((h >= 20) & np.isin(wd, (6, 0, 1, 2, 3))) | ((h < 4) & (wd < 5)); b = b.reindex(full); s.h = b.c.notna().values; keep = s.h | nt; b = b[keep]; s.h = s.h[keep]; b["c"] = b.c.ffill(); s.c = b.c.values; s.o = b.o.fillna(b.c).values; s.lo = b.lo.fillna(b.c).values; s.t = b.index; s.e = b.index + pd.Timedelta(hours=H); s.zt = t.values; s.zc = z.c.values; s.zo = z.o.values; s.K = np.searchsorted(s.zt, s.e.values); s.r = wilder(s.c, n); s.n = len(s.c)
def go(p, buy=30, add=26, sell=40, stop=.2, ent=None, r=None, c=None):
    """거래마다 (매수봉, 추매봉 또는 -1, 끝난 분 위치, 이유, 매수가, 추매가, 끝 가격, 정한 돈 기준 수익)"""
    r = p.r if r is None else r; c = p.c if c is None else c; o, h, lo, K, zc, n = p.o, p.h, p.lo, p.K, p.zc, p.n; T = []; i = 30; armed = True; q0 = 0
    while i < n - 1 or (ent is not None and q0 < len(ent)):
        if ent is not None:
            if q0 >= len(ent): break
            i = ent[q0]; q0 += 1
        else:
            if r[i] > buy: armed = True
            if not (armed and h[i] and r[i] <= buy): i += 1; continue
        p1 = c[i]; p2 = 0.; a = -1; av = p1; lim = p1 * (1 - stop); why = "보유"; x = c[-1]; m = len(zc) - 1; j = i; seen = False
        while j + 1 < n:
            j += 1
            if lo[j] <= lim: q = zc[K[j - 1]:K[j]]; w = np.argmax(q <= lim); x = q[w]; m = K[j - 1] + w; why = "손절"; break
            if h[j]:
                if r[j] >= sell and c[j] / av - 1 - FEE > 0: x = c[j]; m = K[j] - 1; why = "매도"; break
                if not seen and add and c[j] < o[j] and r[j] <= add and r[j] < r[i] and c[j] < p1: p2 = c[j]; a = j; av = 2 / (1 / p1 + 1 / p2)
                seen = True
        v = .5 * (x / p1 - 1 - FEE) + (.5 * (x / p2 - 1 - FEE) if a >= 0 else 0.); T.append((i, a, m, why, p1, p2, x, v, j)); armed = why == "매도"; i = j + 1
    return T
def st(v): v = np.asarray(v); return f"{len(v)}번 승 {(v > 0).mean():.0%} 평균 {v.mean():+.2%} 최악 {v.min():+.1%} 전액 {np.prod(1 + v) - 1:+.0%}" if len(v) else "0번"
R = lambda T: np.array([x[7] for x in T])
