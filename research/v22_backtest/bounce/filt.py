"""반등 규칙 거르기 시험(엔진): 바닥 깊이 g × 250선 기울기(20일) × 신호일 RSI. 기간별 + g 바꿔도 안정한지"""
import sys, importlib.util, warnings, itertools, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/src"); sys.path.insert(0, "/home/user/quant/bot")
import final_engine as E, nasdaq_bot as NB
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"
spec = importlib.util.spec_from_file_location("fe_b", f"{D}/eng/final_engine.py"); EB = importlib.util.module_from_spec(spec); spec.loader.exec_module(EB)
def bsig(P, cfg):
    u, N, g, hold, lag = cfg["u"], cfg["N"], cfg["g"], cfg["hold"], cfg.get("lag", 1)
    sl, rm = cfg.get("slope"), cfg.get("rsi")
    p = np.asarray(P, dtype=float); ps = pd.Series(p); a = ps.rolling(250).mean().to_numpy(); n = len(p)
    d = ps.diff(); up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    R = (100 - 100 / (1 + up / dn)).to_numpy()
    s = np.zeros(n, dtype=bool); j = N; state = None
    while j < n:
        if state is None:
            lo_i = j - N + 1 + int(np.argmin(p[j - N + 1:j + 1])); lo = p[lo_i]
            ok = not np.isnan(a[lo_i]) and lo < a[lo_i] and p[j] >= lo * (1 + u) and lo_i < j and lo / a[lo_i] - 1 > g
            if ok and sl is not None: ok = j >= 270 and a[j] / a[j - 20] - 1 >= sl
            if ok and rm is not None: ok = R[j] >= rm
            if ok: state = (j, lo)
        if state is not None:
            if j - state[0] >= hold or p[j] <= state[1]: state = None
            else: s[j] = True
        j += 1
    if lag: s = np.r_[np.zeros(lag, dtype=bool), s[:-lag]]
    return s
EB.bounce_signal = bsig
def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
PER = (("2000-01-03", None, "00~"), ("2002-01-01", None, "02~"), ("2002-01-01", "2009-12-31", "02~09"), ("2010-02-12", "2017-12-31", "10~17"), ("2018-01-01", None, "18~"), ("2024-12-01", None, "최근2년"))
mb = EB.market("NDX"); base, _ = EB.run(mb, **NB.PARAMS)
b = [st(base, a, c) for a, c, _ in PER]
print("v18 엔진        ", " ".join(f"{l} {x[0]:.1f}" for (_, _, l), x in zip(PER, b)), f"낙폭02~ {b[1][1]:.1f}", flush=True)
rows = []
for g, sl, rm in itertools.product((-0.10, -0.13, -0.15, -0.17, -0.20, -0.30, -9.0), (None, -0.01, -0.005, 0.0), (None, 50)):
    eq, _ = EB.run(mb, **dict(NB.PARAMS, bounce=dict(u=0.10, N=20, g=g, hold=40, lag=1, slope=sl, rsi=rm)))
    r = [st(eq, a, c) for a, c, _ in PER]
    rows.append(dict(g=g, slope=sl, rsi=rm, **{l: x[0] - y[0] for (_, _, l), x, y in zip(PER, r, b)}, dd=r[1][1] - b[1][1]))
    print(f"g{g:+.2f} 기울기{str(sl):6s} RSI{str(rm):4s}", " ".join(f"{l} {x[0]-y[0]:+.1f}" for (_, _, l), x, y in zip(PER, r, b)), f"낙폭 {r[1][1]-b[1][1]:+.1f}", flush=True)
pd.DataFrame(rows).to_pickle(f"{D}/filt.pkl")
