import sys, time, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path[:0] = [f"{SP}/v22/eng", "/home/user/quant/bot"]
import final_engine as E, nasdaq_bot as NB
OD = dict(NB.PARAMS["ovl"], rate=0.9, vol=1.7, vol_k=0.675, er=0.39, ext_k=0.6); sp = list(OD["spike"]); sp[4] = 0.4; OD["spike"] = tuple(sp)
_c = {}
def loader(t):
    tt = "%5EGSPC" if t == "%5EIXIC" else t
    if tt not in _c: _c[tt] = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tt}?period1=-1420070400&period2={int(time.time())}&interval=1d")
    return _c[tt]
E.LOADER = loader; m = E.market("IXIC")
for nm, o in (("D", OD), ("D+S2 a1.0", dict(OD, pv_a=1.0, pv_k=0.0)), ("D+S2 a1.0 ×0.5", dict(OD, pv_a=1.0, pv_k=0.5)), ("D+S2 a1.4", dict(OD, pv_a=1.4, pv_k=0.0))):
    e = E.run(m, **dict(NB.PARAMS, ovl=o))[0]["2000":]; dd = e / e.cummax() - 1; t = dd.idxmin(); pk = e[:t].idxmax()
    print(f"{nm:16s} 2000~ MDD {dd.min()*100:.1f}% ({pk.date()}→{t.date()}) | 2008-10 바닥까지 {(e['2008-11-20']/e[:'2008-11-20'].max()-1)*100:.0f}% | 2020-03 {(e['2020-03-23']/e[:'2020-03-23'].max()-1)*100:.0f}%")
