"""금·채권 섞기를 매일이 아니라 매달/분기 리밸런싱으로 (실제로 할 수 있는 방식), 리밸런싱 비용 0.1%."""
import sys, pandas as pd, numpy as np
SP = sys.argv[1]
dat = pd.read_pickle(f"{SP}/rot/data.pkl"); B, L = dat["B"], dat["L"]
R = {k: pd.read_pickle(f"{SP}/v22/{f}.pkl")["eq"].pct_change().dropna() for k, f in (("3584", "exec2000_c3584"),)}
END = R["3584"].index[-1]
def sim(rs, ws, freq, cost=0.001):
    idx = rs[0].index; X = np.column_stack([r.reindex(idx).fillna(0).values for r in rs]); w = np.array(ws, float)
    per = getattr(idx, {"M": "month", "Q": "quarter", "D": "day"}[freq]) if freq != "D" else np.arange(len(idx))
    yr = idx.year; v = w.copy(); out = []; prev = None
    for i in range(len(idx)):
        key = (yr[i], per[i])
        if prev is not None and key != prev:
            tot = v.sum(); turn = np.abs(v / tot - w).sum() / 2; v = w * tot * (1 - cost * turn)
        prev = key; v = v * (1 + X[i]); out.append(v.sum())
    e = pd.Series(out, idx); return e
def st(e, a, b):
    e = e[a:b]; y = (e.index[-1] - e.index[0]).days / 365.25
    return (e.iloc[-1] / e.iloc[0]) ** (1 / y) * 100 - 100, (e / e.cummax() - 1).min() * 100
P = (("2000~", "2000", END), ("00~12", "2000", "2012"), ("13~", "2013", END), ("최근2년", END - pd.Timedelta(days=730), END))
G2 = L.GOLD; G2B = (L.GOLD + B.BOND) / 2
print("구성".ljust(26) + " | ".join(p[0] for p in P))
for nm, base in R.items():
    for sn, s, w in (("금2(UGL)", [L.GOLD], .8), ("금2+채(UGL·TLT)", [L.GOLD, B.BOND], .7), ("금2+채(UGL·TLT)", [L.GOLD, B.BOND], .6)):
        ws = [w] + [(1 - w) / len(s)] * len(s)
        for f in ("M",):
            e = sim([base] + s, ws, f)
            print(f"{nm}+{sn}{round((1-w)*100)}% {f}".ljust(26) + " | ".join(f"{a:5.1f}/{b:6.1f}" for a, b in (st(e, x, y) for _, x, y in P)))
print(f"3584 혼자 M".ljust(26) + " | ".join(f"{a:5.1f}/{b:6.1f}" for a, b in (st((1 + R["3584"]).cumprod(), x, y) for _, x, y in P)))
DR = pd.read_pickle(f"{SP}/v22/exec2000_D_RSI.pkl")["eq"].pct_change().dropna()
for f in (0.7, 0.65, 0.6, 0.5, 0.45):
    print(f"D+RSI {int(f*100)}% 현금".ljust(26) + " | ".join(f"{a:5.1f}/{b:6.1f}" for a, b in (st((1 + f * DR).cumprod(), x, y) for _, x, y in P)))
