import pickle, numpy as np, pandas as pd
import comp, lab, rb3, lib100
from cands import w, bear
M = comp.M; COMPS = comp.COMPS; NAMES = [c[1] for c in COMPS]
SIG = lib100.signals()
F = pickle.load(open(f"{lab.D}/FINAL.pkl", "rb"))
BASE = {"stable": [NAMES[i] for i in F["st_key"]], "aggr": [NAMES[i] for i in F["ag_key"]]}

def new_comps():
    C = {}
    for tname, (kind, _) in SIG["NDX"].items():
        g = lambda nm, t=tname: SIG[nm][t][1]
        if kind == "off":
            C[f"{tname}→상승x0.5"] = lambda nm, g=g: dict(ov=dict(vt_mult=w(g(nm), 0.5)))
            C[f"{tname}→반등금지"] = lambda nm, g=g: dict(ov=dict(reb_mult=w(g(nm), 0.0)))
            C[f"{tname}→숏확인"] = lambda nm, g=g: dict(ov=dict(short_ok=g(nm)))
        elif kind == "on":
            C[f"{tname}→상승3배"] = lambda nm, g=g: dict(ov=dict(bull_floor=w(g(nm) & ~bear(nm), 3.0, 0.0)))
            C[f"{tname}→하락장1.5배"] = lambda nm, g=g: dict(ov=dict(reb_floor=w(g(nm) & bear(nm), 1.5, 0.0)))
        elif kind == "cal_on":
            C[f"{tname}→상승3배"] = lambda nm, g=g: dict(ov=dict(bull_floor=w(g(nm) & ~bear(nm), 3.0, 0.0)))
            C[f"{tname}→항상3배"] = lambda nm, g=g: dict(ov=dict(bull_floor=w(g(nm), 3.0, 0.0), reb_floor=w(g(nm), 3.0, 0.0)))
        elif kind == "cal_off":
            C[f"{tname}→상승x0.5"] = lambda nm, g=g: dict(ov=dict(vt_mult=w(g(nm), 0.5)))
            C[f"{tname}→상승x0.75"] = lambda nm, g=g: dict(ov=dict(vt_mult=w(g(nm), 0.75)))
        elif kind == "cal_vt":
            C[f"{tname}→상승x1.2"] = lambda nm, g=g: dict(ov=dict(vt_mult=w(g(nm), 1.2)))
    return C
NEW = new_comps()

def mk_for(base_names, new_names):
    bidx = [NAMES.index(n) for n in base_names]
    def mk(nm, m):
        parts = [(COMPS[i][2](nm) if (COMPS[i][0] in rb3.CAL or rb3.is_ext(i)) else rb3.shift_parts(COMPS[i][2](nm), 1)) for i in bidx]
        parts += [NEW[n](nm) for n in new_names]
        return comp.merge(parts)
    return mk

def ev(base_names, new_names, names=("NDX", "IXIC")):
    return lab.evaluate(mk_for(base_names, new_names), M, names)

def score(mode, o, k=0, ref=None):
    q10, q01 = o["QQQ10"][0], o["QQQ01"][0]
    if mode == "stable":
        if q10 < ref["QQQ10"][0] - 1.0 or q01 < ref["QQQ01"][0] - 1.0: return -1e9
        mdd = np.mean([o["IX86-26"][1], o["QQQ01"][1], o["QQQ10"][1]])
        return o["IX86-26"][0] + 0.5 * o["IX86-93"][0] + 0.25 * (q10 + q01) / 2 + 0.25 * mdd - 0.15 * k
    return (q10 + q01 + o["IX86-26"][0]) / 3 - 0.15 * k
