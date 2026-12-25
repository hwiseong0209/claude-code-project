"""실전: 신호는 봇과 똑같이(봉 끝난 뒤), 체결은 늦고 불리하게. 추매분까지 실제 체결 가격으로 다시 계산. 체결 불리함(한쪽): 정규장 0.05%, 프리·애프터 0.15%, 한국 낮 주간거래 0.4%. 수수료 0.2% 왕복 별도."""
import sys, os, numpy as np, pandas as pd; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from core import *
J = pd.read_pickle(f"{SP}/x/J.pkl"); p = P(J); T = go(p); zt = pd.DatetimeIndex(p.zt); KT = lambda t: t.tz_localize("America/New_York").tz_convert("Asia/Seoul")
def slip(t): m = t.hour * 60 + t.minute; return .0005 if 570 <= m < 960 else .0015 if 240 <= m < 1200 else .004
def fill(t, side, delay, sl, sleep):
    t = t + pd.Timedelta(minutes=delay)
    if sleep:
        k = KT(t); s, e = sleep; hh = k.hour + k.minute / 60
        if (s > e and (hh >= s or hh < e)) or (s < e and s <= hh < e): d = k.normalize() + pd.Timedelta(days=1 if hh >= e else 0) + pd.Timedelta(hours=e); t = d.tz_convert("America/New_York").tz_localize(None)
    i = min(zt.searchsorted(t), len(zt) - 1); return zt[i], p.zo[i] * (1 + side * (slip(zt[i]) if sl else 0))
def real(delay=0, sl=False, sleep=None, stop_order=False):
    O = []
    for i, a, m, why, p1, p2, x, v, j in T:
        t1, f1 = fill(p.e[i], 1, delay, sl, sleep); te = zt[m] + pd.Timedelta(minutes=1); so = why == "손절" and stop_order; tx, fx = fill(te, -1, 0 if so else delay, sl, None if so else sleep); r = .5 * (fx / f1 - 1 - FEE) if tx > t1 else 0.
        if a >= 0:
            t2, f2 = fill(p.e[a], 1, delay, sl, sleep); r += .5 * (fx / f2 - 1 - FEE) if tx > t2 else 0.
        O.append((p.e[i], r, why))
    return pd.DataFrame(O, columns="d r why".split())
def show(n, o): m = o.d < "2025-12-24"; print(f"{n:34s}", st(o.r), f"| 앞해 {o.r[m].mean():+.2%} 뒷해 {o.r[~m].mean():+.2%} | 지킨 비율 {o.r.mean() / R(T).mean():.0%} | 손절 평균 {o.r[o.why == '손절'].mean():+.1%}")
print("시험 그대로", st(R(T))); [show(f"{d}분 늦게 + 체결 불리", real(d, True)) for d in (1, 3, 5, 10, 20, 30, 60, 120)]
S = (0.5, 7); show("0:30~7시 잠, 전부 아침에", real(5, True, S)); show("0:30~7시 잠, 손절만 예약 주문", real(5, True, S, True)); show("1~8시 잠, 손절만 예약", real(5, True, (1, 8), True)); show("23~7시 잠, 손절만 예약", real(5, True, (23, 7), True))
h = pd.Series([KT(p.e[x[0]]).hour for x in T]).value_counts().sort_index(); print("1차 신호 시각(한국)", h.to_dict()); print("매도·손절 시각(한국)", pd.Series([KT(zt[x[2]]).hour for x in T]).value_counts().sort_index().to_dict())
g = [(str(KT(e)), k, round(q, 2), round((zt[min(zt.searchsorted(e), len(zt) - 1)] - e).total_seconds() / 3600, 1), f"{p.zo[min(zt.searchsorted(e), len(zt) - 1)] / q - 1:+.1%}") for x in T for e, k, q in ((p.e[x[0]], "1차", x[4]), (p.e[x[1]] if x[1] >= 0 else None, "추매", x[5]), (zt[x[2]] + pd.Timedelta(minutes=1), x[3], x[6])) if e is not None]; print("신호 뒤 10분 넘게 거래가 없던 것", [y for y in g if y[3] > .17])
rng = np.random.default_rng(4)
for s in (.001, .003, .005, .01):
    V = [];
    for _ in range(300):
        c = p.c.copy(); c[p.h] *= 1 + rng.normal(0, s, p.h.sum()); r = wilder(c); t = go(p, r=r); V.append(R(t).mean())
    V = np.array(V); print(f"L3 봉 가격 오차 {s:.1%}", f"중간 {np.median(V):+.2%} 하위5% {np.quantile(V, .05):+.2%} 플러스 {(V > 0).mean():.0%}")
o = real(5, True); n = len(o); y = {k: v.r.values for k, v in o.groupby(o.d.dt.year)}
for w in (500, 1000): g = {k: w * v.sum() for k, v in y.items()}; print(f"{w}만원 고정, 5분 늦게+불리: 해마다 번 돈", {int(k): f"{v:+.0f}만, 세금 뒤 {v - max(0, v - 250) * .22:+.0f}만" for k, v in g.items()})
