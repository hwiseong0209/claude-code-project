"""D vs D+중간선거(mid_k .67) 실행 백테스트."""
import sys, warnings; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path.insert(0, f"{SP}/ptp")
import pandas as pd, sim_p as sim, exec_bt as X
def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
G0 = dict(sim.G); G0.update(X.load_grids(f"{SP}/bounce/grids_s20")); G0.update(X.load_grids(f"{SP}/v22/grids_D"))
GM = X.load_grids(f"{SP}/v22/grids_mid"); print("mid 격자", len(GM), "일")
G1 = dict(G0); G1.update(GM); sim.G = G1
m, _ = sim.run(None); m.to_pickle(f"{SP}/v22/exec_mid.pkl")
b = pd.read_pickle(f"{SP}/bounce/exec_grids_s20.pkl")["eq"]; d = pd.read_pickle(f"{SP}/v22/exec_D.pkl")["eq"]; em = m["eq"]
end = min(b.index[-1], d.index[-1], em.index[-1])
PER = [("2010-02-12", None, "2010~"), ("2010-02-12", "2017-12-31", "2010~17"), ("2018-01-01", None, "2018~"), ("2022-01-01", None, "2022~"), ("2024-12-01", None, "최근2년")]
for nm, e in (("v21", b[:end]), ("D", d[:end]), ("D+mid", em[:end])):
    print(f"{nm:6s}", " | ".join(f"{p} {st(e, a, bb)[0]:.1f}/{st(e, a, bb)[1]:.1f}" for a, bb, p in PER))
yd = d[:end].resample("YE").last().pct_change() * 100; ym = em[:end].resample("YE").last().pct_change() * 100
print("해별 (D+mid)−D:", " ".join(f"{t.year}:{v:+.1f}" for t, v in (ym - yd).dropna().items() if abs(v) > 0.05))
