"""반등 규칙 실행 백테스트: v18 봇 주문표 함수 + (예전 격자 + 반등 구간 새 격자)"""
import sys, os, pickle, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/ptp")
import pandas as pd, sim_p as sim, exec_bt as X
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"
def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
PER = [("2010-02-12", None, "2010~"), ("2010-02-12", "2017-12-31", "2010~17"), ("2014-01-01", None, "2014~"), ("2018-01-01", None, "2018~"), ("2022-01-01", None, "2022~"), ("2024-12-01", None, "최근2년")]
base, _ = sim.run(None); G0 = dict(sim.G)
out = {"v18": base["eq"]}
for lab in sys.argv[1:]:
    G = dict(G0); G.update(X.load_grids(f"{D}/{lab}")); sim.G = G
    df, _ = sim.run(None); df.to_pickle(f"{D}/exec_{lab}.pkl"); out[lab] = df["eq"]
for k, e in out.items():
    print(f"{k:12s}", " | ".join(f"{p} {st(e, a, b)[0]:.2f}" for a, b, p in PER), f"| 낙폭 {st(e, '2010-02-12')[1]:.1f}")
