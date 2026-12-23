import sys, warnings, time, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path[:0] = ["/home/user/quant/src", "/home/user/quant/bot"]
import final_engine as E, nasdaq_bot as NB
OD = dict(NB.PARAMS["ovl"], rate=0.9, vol=1.7, vol_k=0.675, er=0.39, ext_k=0.6); sp = list(OD["spike"]); sp[4] = 0.4; OD["spike"] = tuple(sp)
def st(e, a, b):
    x = e[a:b]; y = (x.index[-1] - x.index[0]).days / 365.25
    return ((x.iloc[-1] / x.iloc[0]) ** (1 / y) - 1) * 100, (x / x.cummax() - 1).min() * 100
for tgt, start in (("%5ENDX", 1986), ("%5EIXIC", 1972), ("%5EGSPC", 1950)):
    _c = {}
    def loader(t, tgt=tgt, _c=_c):
        tt = tgt if t == "%5EIXIC" else t
        if tt not in _c: _c[tt] = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tt}?period1=-1420070400&period2={int(time.time())}&interval=1d")
        return _c[tt]
    E.LOADER = loader; m = E.market("IXIC"); idx = m["idx"]; r1 = pd.Series(m["r1"], idx)
    a = E.run(m, **NB.PARAMS)[0]; d = E.run(m, **dict(NB.PARAMS, ovl=OD))[0]; ix = (1 + r1).cumprod()
    print(f"\n[{tgt}] 기간 | 지수 1배 | v21 | D | D−v21", flush=True)
    per = [(str(y), str(y + 9)) for y in range(start // 10 * 10, 2030, 10)]
    per = [(max(p0, str(start)), p1) for p0, p1 in per] + [(str(start), "2026"), ("2000", "2026")]
    for p0, p1 in per:
        if pd.Timestamp(p0) > idx[-1]: continue
        si, sa, sd = st(ix, p0, p1), st(a, p0, p1), st(d, p0, p1)
        print(f"  {p0}~{min(int(p1), 2026)} | {si[0]:+.1f}/{si[1]:.0f} | {sa[0]:+.1f}/{sa[1]:.0f} | {sd[0]:+.1f}/{sd[1]:.0f} | {sd[0]-sa[0]:+.1f}/{sd[1]-sa[1]:+.1f}", flush=True)
