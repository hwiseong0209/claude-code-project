"""실전 백테스트 2000~ (상장 전 합성 가격): v21 / D / D+RSI v13식."""
import sys, warnings; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path.insert(0, f"{SP}/v22")
import os, pandas as pd, sim2000 as S, exec_bt as X
def lg(d): return X.load_grids(f"{SP}/{d}") if os.path.isdir(f"{SP}/{d}") else {}
G21 = dict(S.sim.G); G21.update(lg("bounce/grids_s20")); G21.update(lg("v22/pre_v21"))
GD = dict(G21); GD.update(lg("v22/pre_D")); GD.update(lg("v22/grids_D"))
GR = dict(GD); GR.update(lg("v22/grids_rsi2"))
out = {}
for nm, G in (("v21", G21), ("D", GD), ("D+RSI v13식", GR)):
    if nm == "D+RSI v13식" and not os.path.isdir(f"{SP}/v22/grids_rsi2"): continue
    df = S.run(G); df.to_pickle(f"{SP}/v22/exec2000_{nm.split()[0].replace('+', '_')}.pkl"); out[nm] = df["eq"]
end = min(e.index[-1] for e in out.values())
PER = [("2000-01-03", None, "2000~"), ("2000-01-03", "2009-12-31", "2000~09"), ("2010-01-01", None, "2010~"), ("2018-01-01", None, "2018~"), ("2024-12-01", None, "최근2년")]
L = [f"실전 백테스트 (2010 전 합성 가격), 끝 {end.date()} — 연수익/MDD"]
for nm, e in out.items():
    e = e[:end]; L.append(f"{nm:12s} " + " | ".join(f"{p} {S.st(e, a, b)[0]:.1f}/{S.st(e, a, b)[1]:.1f}" for a, b, p in PER))
ys = {nm: e[:end].resample("YE").last().pct_change() * 100 for nm, e in out.items()}
for nm in list(out)[1:]:
    L.append(f"해별 {nm}−v21: " + " ".join(f"{t.year}:{v:+.0f}" for t, v in (ys[nm] - ys["v21"]).dropna().items() if abs(v) >= 0.5))
open(f"{SP}/v22/exec2000_result.txt", "w").write("\n".join(L) + "\n"); print("\n".join(L))
