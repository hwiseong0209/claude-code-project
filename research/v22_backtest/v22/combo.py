"""v22 연구 엔진으로 조합 비교: D / +중간선거 / +유가 / +주간지지(하락장) / 전부. 3시장×(02~13, 14~, 00~, 최근2년) + S&P 1950~."""
import sys, time, warnings, itertools, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path[:0] = [f"{SP}/v22/eng", "/home/user/quant/bot"]
import final_engine as E, nasdaq_bot as NB
assert E.__file__.startswith(SP)
E.LOADER = NB.live_loader
OD = dict(NB.PARAMS["ovl"], rate=0.9, vol=1.7, vol_k=0.675, er=0.39, ext_k=0.6); sp = list(OD["spike"]); sp[4] = 0.4; OD["spike"] = tuple(sp)
def P(ovl_extra=None, base=True):
    o = dict(OD if base else NB.PARAMS["ovl"]); o.update(ovl_extra or {}); return dict(NB.PARAMS, ovl=o)
C = {"v21": dict(NB.PARAMS), "D": P(),
     "D+중간선거": P(dict(mid_k=True, cut_k=0.67)), "D+유가": P(dict(oil=0.5, cut_k=0.67)),
     "D+주간지지 a1.0": P(dict(pv_a=1.0, pv_k=0.0)), "D+주간지지 a1.2": P(dict(pv_a=1.2, pv_k=0.0)),
     "D+중간·유가": P(dict(mid_k=True, oil=0.5, cut_k=0.67)),
     "D+전부 a1.0": P(dict(mid_k=True, oil=0.5, cut_k=0.67, pv_a=1.0, pv_k=0.0)), "D+전부 a1.2": P(dict(mid_k=True, oil=0.5, cut_k=0.67, pv_a=1.2, pv_k=0.0)),
     "v21+유가·주간지지 a1.2": P(dict(oil=0.5, cut_k=0.67, pv_a=1.2, pv_k=0.0), base=False)}
def st(e, a, b):
    x = e[a:b]; y = (x.index[-1] - x.index[0]).days / 365.25; return ((x.iloc[-1] / x.iloc[0]) ** (1 / y) - 1) * 100, (x / x.cummax() - 1).min() * 100
PER = (("2002-01-01", "2013-12-31", "02~13"), ("2014-01-01", "2099", "14~"), ("2000-01-01", "2099", "00~"), ("2024-12-01", "2099", "최근2년"))
res = {}
for mk in ("NDX", "IXIC", "SPX"):
    m = E.market(mk); R = {nm: E.run(m, **p)[0] for nm, p in C.items()}; b = R["v21"]
    print(f"\n[{mk}] v21 " + " | ".join(f"{lb} {st(b, a, bb)[0]:.1f}/{st(b, a, bb)[1]:.1f}" for a, bb, lb in PER))
    for nm, e in R.items():
        if nm == "v21": continue
        d = [(st(e, a, bb)[0] - st(b, a, bb)[0], st(e, a, bb)[1] - st(b, a, bb)[1]) for a, bb, lb in PER]; res.setdefault(nm, []).append(d)
        print(f"  {nm:22s}" + " | ".join(f"{x:+.1f}/{y:+.1f}" for x, y in d))
print("\n세 시장 합 (02~13·14~ 수익합 / MDD합, 최소칸):")
for nm, L in res.items():
    a = np.array([[d[0][0], d[1][0]] for d in L]); mm = np.array([[d[0][1], d[1][1]] for d in L])
    print(f"  {nm:22s} 수익합 {a.sum():+.1f} MDD합 {mm.sum():+.1f} | 수익 최소칸 {a.min():+.1f} MDD 최소칸 {mm.min():+.1f}")
# S&P 1950~ 긴 역사
_c = {}
def loader(t):
    tt = "%5EGSPC" if t == "%5EIXIC" else t
    if tt not in _c: _c[tt] = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tt}?period1=-1420070400&period2={int(time.time())}&interval=1d")
    return _c[tt]
E.LOADER = loader; m = E.market("IXIC"); b = E.run(m, **C["v21"])[0]
LP = (("1950", "1975"), ("1976", "1999"), ("2000", "2026"))
print("\nS&P500 1950~ (유가 자료는 2001~만):", "v21 " + " | ".join(f"{a}~{bb[-2:]} {st(b, a, bb)[0]:.1f}/{st(b, a, bb)[1]:.1f}" for a, bb in LP))
for nm in ("D", "D+중간선거", "D+주간지지 a1.0", "D+주간지지 a1.2", "D+전부 a1.2"):
    e = E.run(m, **C[nm])[0]; print(f"  {nm:22s}" + " | ".join(f"{st(e, a, bb)[0]-st(b, a, bb)[0]:+.1f}/{st(e, a, bb)[1]-st(b, a, bb)[1]:+.1f}" for a, bb in LP))
