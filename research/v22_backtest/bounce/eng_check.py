import sys, warnings, pickle; warnings.filterwarnings("ignore")
sys.path.insert(0, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce/eng"); sys.path.insert(1, "/home/user/quant/bot"); sys.path.insert(2, "/home/user/quant/src")
import final_engine as E, nasdaq_bot as NB
print("engine", E.__file__)
sys.path.insert(0, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"); import strat
m = E.market("NDX")
base, _ = E.run(m, **NB.PARAMS)
PER = [("2002-01-01", None), ("2002-01-01", "2013-12-31"), ("2014-01-01", None), ("2024-12-01", None)]
b = [strat.st(base, a, c) for a, c in PER]; print("v18 엔진", [round(x[0], 2) for x in b], round(b[0][1], 1))
for g in (-0.10, -0.15):
    e, _ = E.run(m, **NB.PARAMS, bounce=dict(u=0.10, N=20, g=g, hold=40, lag=1))
    r = [strat.st(e, a, c) for a, c in PER]
    print(f"엔진 안에 넣은 반등 규칙 g{g:+.2f}", [round(x[0], 2) for x in r], round(r[0][1], 1), "차이", [round(r[i][0] - b[i][0], 2) for i in range(4)])
