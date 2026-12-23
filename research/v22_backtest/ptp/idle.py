import sys, warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
import sim
X, NB = sim.X, sim.NB
df, tr, tk = X.simulate7(sim.G, sim.IDX, "real", cash0=14000.0, keep=True)
rows = []
for B, (ht, hp, cash, hs, sx, orders, sorders, budget) in tk.items():
    res = sum(o[2] * o[3] * (1 + NB.FEE) for o in orders if "매수" in o[1])
    res += sum(o[2] * o[3] * (1 + NB.FEE) for o in (sorders or []) if "매수" in o[1]) if sorders else 0.0
    t0, s0 = float(sim.T[B]), float(sim.S[B]); c0 = float(sim.SO.close[B]) if not pd.isna(sim.SO.close[B]) else 0
    eq = cash + ht * t0 + hp * s0 + hs * c0
    rows.append(dict(date=B, eq=eq, free=max(cash - res, 0) / eq, cashw=cash / eq))
F = pd.DataFrame(rows).set_index("date")
F.to_pickle("idle.pkl")
print(F.describe().round(3).to_string())
