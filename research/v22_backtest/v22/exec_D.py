"""v21 실행 백테스트 vs D 격자 실행 백테스트 (같은 봇 주문표 함수)."""
import sys, warnings; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path.insert(0, f"{SP}/ptp")
import pandas as pd, sim_p as sim, exec_bt as X
def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
G0 = dict(sim.G); G0.update(X.load_grids(f"{SP}/bounce/grids_s20")); sim.G = G0
b, _ = sim.run(None)
GD = dict(G0); GD.update(X.load_grids(f"{SP}/v22/grids_D")); sim.G = GD
d, _ = sim.run(None); d.to_pickle(f"{SP}/v22/exec_D.pkl")
eb, ed = b["eq"], d["eq"]; end = min(eb.index[-1], ed.index[-1]); print("끝", eb.index[-1].date(), ed.index[-1].date())
PER = [("2010-02-12", None, "2010~"), ("2010-02-12", "2017-12-31", "2010~17"), ("2018-01-01", None, "2018~"), ("2022-01-01", None, "2022~"), ("2024-12-01", None, "최근2년")]
for nm, e in (("v21", eb), ("D", ed[:end])):
    print(f"{nm:4s}", " | ".join(f"{p} {st(e, a, bb)[0]:.1f}/{st(e, a, bb)[1]:.1f}" for a, bb, p in PER))
yb = eb.resample("YE").last().pct_change() * 100; yd = ed[:end].resample("YE").last().pct_change() * 100
print("해별 D−v21:", " ".join(f"{t.year}:{v:+.1f}" for t, v in (yd - yb).dropna().items()))
print("D 2026-12-18까지:", f"{(ed / ed.cummax() - 1).iloc[-1] * 100:.1f}% (고점 대비 지금)")
