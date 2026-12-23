import sys, importlib.util, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/src"); sys.path.insert(0, "/home/user/quant/bot")
import nasdaq_bot as NB
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"
spec = importlib.util.spec_from_file_location("fe_b", f"{D}/eng/final_engine.py"); EB = importlib.util.module_from_spec(spec); spec.loader.exec_module(EB)
def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
PER = (("2002-01-01", None, "02~"), ("2002-01-01", "2009-12-31", "02~09"), ("2010-02-12", "2017-12-31", "10~17"), ("2018-01-01", None, "18~"), ("2024-12-01", None, "최근2년"))
mb = EB.market("NDX")
for g in [float(x) for x in sys.argv[1:]]:
    for u in (0.08, 0.10, 0.12):
        cfg = dict(u=u, N=20, g=g, hold=40, lag=1); eq, _ = EB.run(mb, **dict(NB.PARAMS, bounce=cfg))
        print(f"g{g:+.2f} u{u:.2f}", " ".join(f"{l} {st(eq, a, b)[0]:.1f}" for a, b, l in PER), f"낙폭 {st(eq, '2002-01-01')[1]:.1f}", flush=True)
