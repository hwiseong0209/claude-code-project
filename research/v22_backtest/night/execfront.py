"""실전(실행) 백테스트 자산곡선으로 비교: 후보·금채권 섞기 vs D+RSI 비중 줄이기(현금)."""
import sys, pandas as pd, numpy as np
SP = sys.argv[1]
dat = pd.read_pickle(f"{SP}/rot/data.pkl"); B, L = dat["B"], dat["L"]
SL = {"금2": L.GOLD, "금2채": (L.GOLD + B.BOND) / 2}
R = {}
for k, f in (("v21", "exec2000_v21"), ("D+RSI", "exec2000_D_RSI"), ("2123", "exec2000_c2123")):
    e = pd.read_pickle(f"{SP}/v22/{f}.pkl")["eq"]; R[k] = e.pct_change().dropna()
END = min(r.index[-1] for r in R.values())
def st(r, a, b):
    r = r[a:b]; e = (1 + r).cumprod(); y = (e.index[-1] - e.index[0]).days / 365.25
    return (e.iloc[-1] ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
P = (("2000~", "2000", END), ("00~12", "2000", "2012"), ("13~", "2013", END), ("최근2년", END - pd.Timedelta(days=730), END))
def row(nm, r):
    return nm.ljust(16) + " | ".join(f"{a:5.1f}/{b:6.1f}" for a, b in (st(r, x, y) for _, x, y in P))
print("실전 백테스트 끝", END.date(), "— 연수익/MDD", " | ".join(p[0] for p in P))
rows = {}
for k in R: rows[k] = R[k]
for s, w in (("금2", .8), ("금2채", .7), ("금2채", .6)):
    g = SL[s].reindex(R["2123"].index).fillna(0)
    rows[f"2123+{s}{round((1-w)*100)}%"] = w * R["2123"] + (1 - w) * g
    rows[f"D+RSI+{s}{round((1-w)*100)}%"] = w * R["D+RSI"] + (1 - w) * g.reindex(R["D+RSI"].index).fillna(0)
for k, r in rows.items(): print(row(k, r))
print("-- D+RSI 비중만 줄이기(나머지 현금 0%)")
for f in (0.9, 0.85, 0.8, 0.7, 0.6, 0.5): print(row(f"D+RSI {int(f*100)}%", f * R["D+RSI"]))
print("gold 범위", SL["금2"].index[0].date(), SL["금2"].index[-1].date())
