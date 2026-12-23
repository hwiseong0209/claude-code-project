import sys, pickle, copy; SP = sys.argv[1]; sys.path[:0] = [f"{SP}/night"]
from multiprocessing import Pool
import numpy as np, pandas as pd, lib
from lib import params, D0, E
ORG = E.bounce_signal
def sig(P, cfg):
    mode = cfg.get("mode")
    if not mode: return ORG(P, cfg)
    u, N, g, lag = cfg["u"], cfg["N"], cfg["g"], cfg.get("lag", 1); p = np.asarray(P, float); a = pd.Series(p).rolling(250).mean().to_numpy(); n = len(p); gpk = pd.Series(p / a - 1).rolling(250, min_periods=1).max().to_numpy(); mn = pd.Series(p).rolling(20).min().shift(1).to_numpy(); s = np.zeros(n, bool); state = None
    for j in range(N, n):
        ab = p[j] > a[j]
        if state is None:
            lo_i = j - N + 1 + int(np.argmin(p[j - N + 1:j + 1])); lo = p[lo_i]
            ok = not np.isnan(a[lo_i]) and lo < a[lo_i] and p[j] >= lo * (1 + u) and lo_i < j and lo / a[lo_i] - 1 > g and not np.isnan(a[j - 20]) and a[j] / a[j - 20] - 1 >= cfg["slope"] and not gpk[j] > cfg["bubble"]
            if ok and mode in ("가", "라") and ab: ok = False
            if ok and mode == "다" and p[j] <= p[lo_i:j + 1].max() * .9: ok = False
            if ok: state = [lo, p[j]]; s[j] = True; continue
        else:
            state[1] = max(state[1], p[j]); out = p[j] <= state[0]
            if mode in ("가", "라"): out |= ab
            if mode in ("나", "라"): out |= p[j] <= mn[j]
            if mode == "다": out |= p[j] <= state[1] * .9
            if out: state = None
            else: s[j] = True
    return np.r_[np.zeros(lag, bool), s[:-lag]] if lag else s
E.bounce_signal = sig; B0 = params(D0); MK = pickle.load(open(f"{SP}/night/long_mk.pkl", "rb"))
def bc(**k): return dict(B0, bounce=dict(B0["bounce"], **k))
def ov(f): m = {k: v.copy() if hasattr(v, "copy") else v for k, v in f.items()}; return m
C = {"지금 v22": (B0, ()), "반등 규칙 없음": ({k: v for k, v in B0.items() if k != "bounce"}, ()), "반등 (가) 250선까지": (bc(mode="가"), ()), "반등 (나) 20일저점 따라": (bc(mode="나"), ()), "반등 (다) 고점-10%": (bc(mode="다"), ()), "반등 (라) 가+나": (bc(mode="라"), ()), "숏 20일 제한 뺌": (dict(B0, tstop=99999), ()), "월말월초 뺌": (B0, ("tom_eve",)), "FOMC 뺌": (B0, ("fomc_eve",)), "산타 뺌": (B0, ("santa_eve",)), "달력 전부 뺌": (B0, ("tom_eve", "fomc_eve", "santa_eve")), "(가)+숏제한 뺌": (dict(bc(mode="가"), tstop=99999), ()), "(나)+숏제한 뺌": (dict(bc(mode="나"), tstop=99999), ())}
def one(q):
    n, k = q; p, off = C[n]; m = dict(MK[k])
    for f in off:
        if f in m: m[f] = pd.Series(False, index=m["idx"])
    e, _ = E.run(m, **p); return n, k, e
def ste(e, a, b=None): x = e[a:b]; y = (x.index[-1] - x.index[0]).days / 365.25; return ((x.iloc[-1] / x.iloc[0]) ** (1 / y) - 1) * 100, (x / x.cummax() - 1).min() * 100
if __name__ == "__main__":
    print(list(MK), {k: (str(v["idx"][0].date()), str(v["idx"][-1].date())) for k, v in MK.items()}, "달력 열", [x for x in MK["NDX"] if "eve" in x])
    with Pool(4) as pl: R = {(n, k): e for n, k, e in pl.imap_unordered(one, [(n, k) for n in C for k in MK])}
    pd.to_pickle(R, f"{SP}/v22/nolim/R.pkl"); PE = (("2000-01-03", None, "2000~"), ("2000-01-03", "2012-12-31", "00~12"), ("2010-01-01", None, "2010~"), ("2021-12-22", None, "5년"), ("2024-12-22", None, "최근2년"))
    for n in C: print(f"{n:16s}", " | ".join(f"{l} {ste(R[n,'NDX'],a,b)[0]:.1f}/{ste(R[n,'NDX'],a,b)[1]:.1f}" for a, b, l in PE), "|| 종합", "{:.1f}/{:.1f}".format(*ste(R[n, "IXIC"], "2000-01-03")), "S&P", "{:.1f}/{:.1f}".format(*ste(R[n, "SPX"], "2000-01-03")), "| 옛날", " ".join("{:.1f}/{:.0f}".format(*ste(R[n, k], a, b)) for k, a, b in (("SPX", "1950", "1999"), ("IXIC", "1972", "1999"), ("NDX", "1986", "1999"))))
