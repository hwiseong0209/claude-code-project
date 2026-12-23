"""중간선거 뒤 N개월 상승장 롱 최소 pm_L (D+중간선거 위에). 3시장 2000~ + S&P 1950~."""
import sys, time, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path[:0] = [f"{SP}/v22/eng2", "/home/user/quant/bot"]
import final_engine as E, nasdaq_bot as NB
assert E.__file__.startswith(SP); E.LOADER = NB.live_loader
OD = dict(NB.PARAMS["ovl"], rate=0.9, vol=1.7, vol_k=0.675, er=0.39, ext_k=0.6); sp = list(OD["spike"]); sp[4] = 0.4; OD["spike"] = tuple(sp)
def P(**kw): o = dict(OD); o.update(kw); return dict(NB.PARAMS, ovl=o)
C = {"D": P(), "D+mid": P(mid_k=0.67)}
for m_ in (3, 6, 12):
    for L_ in (3.0, 2.0):
        C[f"D+mid+선거후{m_}달 L≥{L_:.0f}"] = P(mid_k=0.67, pm_m=m_, pm_L=L_)
def st(e, a, b):
    x = e[a:b]; y = (x.index[-1] - x.index[0]).days / 365.25; return ((x.iloc[-1] / x.iloc[0]) ** (1 / y) - 1) * 100, (x / x.cummax() - 1).min() * 100
PER = (("2000-01-01", "2013-12-31", "00~13"), ("2014-01-01", "2099", "14~"), ("2000-01-01", "2099", "00~"), ("2024-12-01", "2099", "최근2년"))
for mk in ("NDX", "IXIC", "SPX"):
    m = E.market(mk); R = {nm: E.run(m, **p)[0] for nm, p in C.items()}; b = R["D+mid"]
    print(f"\n[{mk}] D+mid " + " | ".join(f"{lb} {st(b, a, bb)[0]:.1f}/{st(b, a, bb)[1]:.1f}" for a, bb, lb in PER), flush=True)
    for nm, e in R.items():
        if nm == "D+mid": continue
        print(f"  {nm:22s}" + " | ".join(f"{st(e, a, bb)[0] - st(b, a, bb)[0]:+.1f}/{st(e, a, bb)[1] - st(b, a, bb)[1]:+.1f}" for a, bb, lb in PER), flush=True)
_c = {}
def loader(t):
    tt = "%5EGSPC" if t == "%5EIXIC" else t
    if tt not in _c: _c[tt] = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tt}?period1=-1420070400&period2={int(time.time())}&interval=1d")
    return _c[tt]
E.LOADER = loader; m = E.market("IXIC"); R = {nm: E.run(m, **p)[0] for nm, p in C.items()}; b = R["D+mid"]
LP = (("1950", "1975"), ("1976", "1999"), ("2000", "2026"))
print("\nS&P500 긴 역사 D+mid " + " | ".join(f"{a}~{bb[-2:]} {st(b, a, bb)[0]:.1f}/{st(b, a, bb)[1]:.1f}" for a, bb in LP))
for nm, e in R.items():
    if nm == "D+mid": continue
    print(f"  {nm:22s}" + " | ".join(f"{st(e, a, bb)[0] - st(b, a, bb)[0]:+.1f}/{st(e, a, bb)[1] - st(b, a, bb)[1]:+.1f}" for a, bb in LP), flush=True)
