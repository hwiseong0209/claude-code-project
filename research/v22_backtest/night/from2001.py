import sys, runpy, pandas as pd, numpy as np
SP = sys.argv[1]
g = runpy.run_path(f"{SP}/night/execreb.py", run_name="lib") if False else None
dat = pd.read_pickle(f"{SP}/rot/data.pkl"); B, L = dat["B"], dat["L"]
def ld(f): return pd.read_pickle(f"{SP}/v22/{f}.pkl")["eq"].pct_change().dropna()
R = {"v21": ld("exec2000_v21"), "D": ld("exec2000_D"), "D+RSI": ld("exec2000_D_RSI"), "2123": ld("exec2000_c2123"), "3584": ld("exec2000_c3584")}
def sim(rs, ws, cost=0.001):
    idx = rs[0].index; X = np.column_stack([r.reindex(idx).fillna(0).values for r in rs]); w = np.array(ws, float)
    v = w.copy(); out = []; prev = None
    for i, t in enumerate(idx):
        key = (t.year, t.month)
        if prev is not None and key != prev:
            tot = v.sum(); turn = np.abs(v / tot - w).sum() / 2; v = w * tot * (1 - cost * turn)
        prev = key; v = v * (1 + X[i]); out.append(v.sum())
    return pd.Series(out, idx)
S0 = "2020-01-01"
rows = []
for k in ("v21", "D", "D+RSI", "2123", "3584"):
    rows.append((k, (1 + R[k][S0:]).cumprod()))
for nm, base, s, w in (("2123+금20%", "2123", [L.GOLD], .8), ("3584+금20%", "3584", [L.GOLD], .8),
                       ("3584+금·채30%", "3584", [L.GOLD, B.BOND], .7), ("3584+금·채40%", "3584", [L.GOLD, B.BOND], .6)):
    ws = [w] + [(1 - w) / len(s)] * len(s)
    rows.append((nm, sim([R[base][S0:]] + [x[S0:] for x in s], ws)))
print("기간", S0, "~", rows[0][1].index[-1].date())
print("모델 | 1000만원→ | 누적 | 연평균 | 해별MDD평균 | 최대MDD(시기) | 지금 고점대비")
for nm, e in rows:
    e = e / e.iloc[0]; dd = e / e.cummax() - 1
    y = (e.index[-1] - e.index[0]).days / 365.25; cagr = e.iloc[-1] ** (1 / y) - 1
    ym = [((g / g.cummax()) - 1).min() for _, g in e.groupby(e.index.year)]
    t = dd.idxmin(); pk = e[:t].idxmax()
    print(f"{nm} | {1000*e.iloc[-1]:,.0f}만 | {(e.iloc[-1]-1)*100:+,.0f}% | {cagr*100:.1f}% | {np.mean(ym)*100:.1f}% | {dd.min()*100:.1f}% ({pk:%y.%m}~{t:%y.%m}) | {dd.iloc[-1]*100:.1f}%")
