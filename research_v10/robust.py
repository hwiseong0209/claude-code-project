import sys, pickle, numpy as np, pandas as pd
import comp, lab
COMPS, M, E = comp.COMPS, comp.M, lab.E
NAMES = [c[1] for c in COMPS]

def shift_parts(parts, k=1):
    """모든 덧씌움 신호를 k일 늦게(실행 지연 테스트)"""
    out = {}
    for key, v in parts.items():
        if key == "ov":
            out["ov"] = {kk: (vv.shift(k).bfill() if isinstance(vv, pd.Series) else vv) for kk, vv in v.items()}
        elif key in ("rsi_ok", "cash_r") and isinstance(v, pd.Series):
            out[key] = v.shift(k).bfill() if key == "rsi_ok" else v
        else:
            out[key] = v
    return out

def run(idxs, lag=0, names=("NDX", "IXIC", "SPX")):
    def mk(nm, m):
        p = comp.merge([COMPS[i][2](nm) for i in idxs])
        return shift_parts(p, lag) if lag else p
    return lab.evaluate(mk, M, names)

def fmt(o): return {k: f"{v[0]}/{v[1]:.0f}" for k, v in o.items()}

EPIS = [("NDX", "2026-10-01", "2026-11-27", "2026.10~11"), ("NDX", "2022-01-01", "2022-12-31", "2022"), ("NDX", "2020-02-01", "2020-04-30", "2020코로나"),
        ("NDX", "2018-10-01", "2018-12-31", "2018Q4"), ("NDX", "2007-10-01", "2009-03-31", "2008위기(QQQ)"), ("NDX", "2000-03-01", "2002-12-31", "닷컴(QQQ)"),
        ("IXIC", "1987-08-01", "1987-12-31", "1987"), ("IXIC", "1990-01-01", "1990-12-31", "1990"), ("SPX", "1973-01-01", "1974-12-31", "1973~74"),
        ("SPX", "1966-01-01", "1982-12-31", "1966~82횡보"), ("SPX", "2000-01-01", "2012-12-31", "2000~12횡보")]
def episodes(eqs):
    r = {}
    for nm, a, b, lab_ in EPIS:
        e = eqs[nm][(eqs[nm].index >= a) & (eqs[nm].index <= b)]
        r[lab_] = f"{(e.iloc[-1] / e.iloc[0] - 1) * 100:+.0f}%"
    return r

def report(idxs, title):
    o, eqs = run(idxs)
    o1, _ = run(idxs, lag=1)
    print(f"\n### {title}\n구성: {[NAMES[i] for i in idxs]}")
    print("결과       :", fmt(o)); print("하루늦게   :", fmt(o1))
    print("위기구간   :", episodes(eqs))
    base = o
    print("빼기 테스트 (그 기법 빼면):")
    for i in idxs:
        oo, _ = run([j for j in idxs if j != i])
        print(f"  - {NAMES[i]:28s}", fmt(oo))
    return o, eqs

if __name__ == "__main__":
    tag = sys.argv[1]
    d = pickle.load(open(f"{lab.D}/search_{tag}.pkl", "rb"))
    report(list(d["key"]), tag)

CAL = {"bull_tom", "fomc", "bull_hallo"}
def run2(idxs, lag=1, names=("NDX", "IXIC", "SPX")):
    """달력 기법은 그대로, 나머지 신호만 lag일 늦게"""
    def mk(nm, m):
        parts = []
        for i in idxs:
            p = COMPS[i][2](nm)
            parts.append(p if COMPS[i][0] in CAL or lag == 0 else shift_parts(p, lag))
        return comp.merge(parts)
    return lab.evaluate(mk, M, names)
