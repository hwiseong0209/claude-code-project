"""엔진(2002~): v18 vs 반등 규칙 g, 2002~09 구간별 기여"""
import sys, importlib.util, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/src"); sys.path.insert(0, "/home/user/quant/bot")
import final_engine as E, nasdaq_bot as NB
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"
spec = importlib.util.spec_from_file_location("fe_b", f"{D}/eng/final_engine.py"); EB = importlib.util.module_from_spec(spec); spec.loader.exec_module(EB)
def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
m = E.market("NDX"); base, _ = E.run(m, **NB.PARAMS)
PER = (("2002-01-01", None, "02~"), ("2002-01-01", "2009-12-31", "02~09"), ("2010-02-12", None, "10~"), ("2024-12-01", None, "최근2년"))
print("v18 엔진  ", " ".join(f"{l} {st(base, a, b)[0]:.2f}" for a, b, l in PER), f"낙폭 {st(base, '2002-01-01')[1]:.1f}")
for g in (-0.15, -0.10):
    cfg = dict(u=0.10, N=20, g=g, hold=40, lag=1)
    mb = EB.market("NDX"); eq, _ = EB.run(mb, **dict(NB.PARAMS, bounce=cfg))
    print(f"반등 g{g:+.2f}", " ".join(f"{l} {st(eq, a, b)[0]:.2f}" for a, b, l in PER), f"낙폭 {st(eq, '2002-01-01')[1]:.1f}")
    bon = pd.Series(EB.bounce_signal(mb["P"].to_numpy(), cfg), mb["idx"])
    j = eq.index.intersection(base.index); rel = eq[j] / base[j]; on = bon.reindex(j).fillna(False).astype(bool)
    rows = []
    for _, d in on[on].groupby((on != on.shift()).cumsum()[on]):
        a, b = d.index[0], d.index[-1]; ia, ib = j.get_loc(a), min(j.get_loc(b) + 5, len(j) - 1)
        rows.append(f"{a.date()}({len(d)}일) {(rel.iloc[ib] / rel.iloc[max(ia - 1, 0)] - 1) * 100:+.1f}%")
    print("  구간:", " / ".join(rows))
