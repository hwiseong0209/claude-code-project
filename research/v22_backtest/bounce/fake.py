"""v20 가짜 반등 거르기 시험(엔진): ① 금리 급등 중이면 안 삼(엔진에 이미 있는 10년 금리 6개월 변화 기준) ② 구간 안 손절(고점 대비 / 진입가 대비)"""
import sys, warnings, itertools, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/src"); sys.path.insert(0, "/home/user/quant/bot")
import final_engine as E, nasdaq_bot as NB
m = E.market("NDX"); idx = m["idx"]; P = m["P"]; v = P.to_numpy()
tnx = m["tnx"].reindex(idx).ffill(); RC = (tnx.shift(1) - tnx.shift(127)).to_numpy()     # 엔진과 같은 '10년 금리 6개월 변화(전날 기준)'
BASE = dict(u=0.10, N=20, g=-0.20, hold=40, lag=1, slope=-0.005)
def sig(Pa, cfg):
    u, N, g, hold, lag = cfg["u"], cfg["N"], cfg["g"], cfg["hold"], cfg.get("lag", 1)
    p = np.asarray(Pa, dtype=float); a = pd.Series(p).rolling(250).mean().to_numpy(); n = len(p)
    s = np.zeros(n, dtype=bool); j = N; state = None
    rcap, trail, stop = cfg.get("rcap"), cfg.get("trail"), cfg.get("stop")
    while j < n:
        if state is None:
            lo_i = j - N + 1 + int(np.argmin(p[j - N + 1:j + 1])); lo = p[lo_i]
            ok = not np.isnan(a[lo_i]) and lo < a[lo_i] and p[j] >= lo * (1 + u) and lo_i < j and lo / a[lo_i] - 1 > g
            if ok and cfg.get("slope") is not None: ok = j >= 20 and not np.isnan(a[j - 20]) and a[j] / a[j - 20] - 1 >= cfg["slope"]
            if ok and rcap is not None: ok = not (RC[j] > rcap)
            if ok: state = [j, lo, p[j], p[j]]
        if state is not None:
            state[3] = max(state[3], p[j])
            end = j - state[0] >= hold or p[j] <= state[1]
            if trail is not None and p[j] <= state[3] * (1 - trail): end = True
            if stop is not None and p[j] <= state[2] * (1 - stop): end = True
            if end: state = None
            else: s[j] = True
        j += 1
    if lag: s = np.r_[np.zeros(lag, dtype=bool), s[:-lag]]
    return s
E.bounce_signal = sig
assert np.array_equal(sig(v, BASE), E.__dict__["bounce_signal"](v, BASE))
def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
def mworst(e): return (e.resample("ME").last().pct_change().min()) * 100
PER = (("2000-01-03", None, "00~"), ("2002-01-01", None, "02~"), ("2002-01-01", "2009-12-31", "02~09"), ("2010-02-12", "2017-12-31", "10~17"), ("2018-01-01", None, "18~"), ("2024-12-01", None, "최근2년"))
P0 = {k: x for k, x in NB.PARAMS.items() if k != "bounce"}
ref, _ = E.run(m, **dict(P0, bounce=BASE)); rb = [st(ref, a, b) for a, b, _ in PER]
print("v20 엔진      ", " ".join(f"{l} {x[0]:.1f}" for (_, _, l), x in zip(PER, rb)), f"낙폭02~ {rb[1][1]:.1f} 최악달 {mworst(ref[ref.index>='2002']):.1f}", flush=True)
# 사건별 금리 변화
s = pd.Series(sig(v, BASE), idx); grp = (s != s.shift()).cumsum()[s]
print("v20 사건별 10년 금리 6개월 변화(%p):", " ".join(f"{d.index[0].date()}:{RC[idx.get_loc(d.index[0]) - 1]:+.2f}" for _, d in s[s].groupby(grp)))
V = [("금리 +0.5%p↑ 안 삼", dict(rcap=0.5)), ("금리 +0.75%p↑ 안 삼(엔진 기준)", dict(rcap=0.75)), ("금리 +1.0%p↑ 안 삼", dict(rcap=1.0))]
V += [(f"고점 대비 −{int(k*100)}% 손절", dict(trail=k)) for k in (0.06, 0.08, 0.10, 0.12, 0.15)]
V += [(f"진입가 대비 −{int(k*100)}% 손절", dict(stop=k)) for k in (0.03, 0.05, 0.07)]
V += [("금리 0.75 + 고점 −10%", dict(rcap=0.75, trail=0.10))]
for nm, extra in V:
    eq, _ = E.run(m, **dict(P0, bounce=dict(BASE, **extra))); r = [st(eq, a, b) for a, b, _ in PER]
    print(f"{nm:22s}", " ".join(f"{l} {x[0]-y[0]:+.1f}" for (_, _, l), x, y in zip(PER, r, rb)), f"| 낙폭 {r[1][1]-rb[1][1]:+.1f} 최악달 {mworst(eq[eq.index>='2002']):.1f}", flush=True)
