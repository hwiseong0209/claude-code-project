import sys, importlib.util, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/src"); sys.path.insert(0, "/home/user/quant/bot")
import nasdaq_bot as NB
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/v22"
spec = importlib.util.spec_from_file_location("fe22", f"{D}/src/final_engine.py"); W = importlib.util.module_from_spec(spec); spec.loader.exec_module(W)
def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
m = W.market("NDX"); B = NB.PARAMS["bounce"]; P0 = {k: v for k, v in NB.PARAMS.items() if k != "bounce"}
PER = (("2000-01-03", None, "00~"), ("2002-01-01", None, "02~"), ("2002-01-01", "2009-12-31", "02~09"), ("2010-02-12", None, "10~"), ("2018-01-01", None, "18~"), ("2022-01-01", None, "22~"), ("2024-12-01", None, "최근2년"))
for nm, prm in [("v18", P0), ("v21", dict(P0, bounce=B))] + [(f"v21+maxd{md}", dict(P0, bounce=dict(B, maxd=md))) for md in (14, 15, 16, 17)]:
    e, _ = W.run(m, **prm); mo = e.resample("ME").last().pct_change().dropna()
    print(f"{nm:12s}", " ".join(f"{l} {st(e, a, b)[0]:.1f}" for a, b, l in PER), f"| 낙폭02~ {st(e, '2002-01-01')[1]:.1f} 10~ {st(e, '2010-02-12')[1]:.1f} 최악달02~ {mo[mo.index >= '2002'].min() * 100:.1f}")
    if nm.endswith("16"):
        s = pd.Series(W.bounce_signal(m["P"].to_numpy(), dict(B, maxd=16)), m["idx"])
        print("  QQQ 기준 반등:", " ".join(f"{g.index[0]:%Y-%m-%d}({len(g)})" for _, g in s[s].groupby((s != s.shift()).cumsum()[s])))
