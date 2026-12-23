import sys, itertools, pickle, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore")
sys.path.insert(0, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce")
import strat, final_engine as E
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"
V = pickle.load(open(f"{D}/v15eng.pkl", "rb"))
MK = {}
for mk in ("NDX", "IXIC", "SPX"):
    m = E.market(mk); MK[mk] = dict(eq=V[mk]["eq"], P=m["P"], r3=m["r3"], ri=m["ri"], cv=m["cash"], ma=m["P"].rolling(250).mean())
PER = [("2002-01-01", None), ("2002-01-01", "2013-12-31"), ("2014-01-01", None), ("2024-12-01", None)]
base = {mk: [strat.st(R["eq"], a, b) for a, b in PER] for mk, R in MK.items()}
rows = []
for u, N, g, mild, lag in itertools.product((0.05, 0.08, 0.10, 0.12, 0.15), (20, 40, 60), (-0.15, -0.2, -0.25, -0.3, -1.0), ("ma", 20, 30, 40, 60, 80, 120), (0, 1)):
    r = dict(u=u, N=N, g=g, mild=mild, lag=lag)
    for mk, R in MK.items():
        e = strat.hybrid(R, strat.signals(R["P"], R["ma"], u, N, g, 0, 0, mild, lag))
        for i, (a, b) in enumerate(PER):
            c, dd = strat.st(e, a, b); r[f"{mk}_{i}"] = c - base[mk][i][0]
            if i == 0: r[f"{mk}_dd"] = dd - base[mk][0][1]
    rows.append(r)
df = pd.DataFrame(rows); df.to_pickle(f"{D}/mild.pkl")
c6 = [f"{mk}_{i}" for mk in MK for i in (1, 2)]; df["min6"] = df[c6].min(axis=1)
cN = [f"{mk}_{i}" for mk in ("NDX", "IXIC") for i in (1, 2)]; df["minN"] = df[cN].min(axis=1)
print(f"조합 {len(df)} · 3시장×두 기간 모두 + {int((df.min6 > 0).sum())} · 나스닥 두 시장×두 기간 모두 + {int((df.minN > 0).sum())}")
print(df.sort_values("min6", ascending=False).head(12).round(2).to_string(index=False))
print(df.sort_values("minN", ascending=False).head(12).round(2).to_string(index=False))
