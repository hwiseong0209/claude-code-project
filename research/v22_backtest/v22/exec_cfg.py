"""임의 후보 실전 백테스트 2000~ (그 후보 격자만 사용, 빈 날 있으면 중단) + 비교. 사용: exec_cfg.py <격자폴더> <이름>"""
import sys, os, warnings; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path.insert(0, f"{SP}/v22")
import pandas as pd, sim2000 as S, exec_bt as X
GD, NM = sys.argv[1], sys.argv[2]
G = X.load_grids(GD); ks = sorted(G); print("격자", len(G), ks[0], ks[-1], flush=True)
df = S.run(G); df.to_pickle(f"{SP}/v22/exec2000_{NM}.pkl"); e = df["eq"]
PER = [("2000-01-03", None, "2000~"), ("2000-01-03", "2012-12-31", "2000~12"), ("2013-01-01", None, "2013~"), ("2010-01-01", None, "2010~"), ("2024-12-01", None, "최근2년")]
L = [f"{NM} 실전 백테스트 끝 {e.index[-1].date()}: " + " | ".join(f"{p} {S.st(e, a, b)[0]:.1f}/{S.st(e, a, b)[1]:.1f}" for a, b, p in PER)]
for f in ("exec2000_v21", "exec2000_D", "exec2000_D_RSI"):
    p = f"{SP}/v22/{f}.pkl"
    if os.path.exists(p):
        o = pd.read_pickle(p)["eq"][:e.index[-1]]; L.append(f"  비교 {f[9:]}: " + " | ".join(f"{pp} {S.st(o, a, b)[0]:.1f}/{S.st(o, a, b)[1]:.1f}" for a, b, pp in PER))
open(f"{SP}/v22/exec_{NM}_result.txt", "w").write("\n".join(L) + "\n"); print("\n".join(L))
