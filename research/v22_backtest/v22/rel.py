import sys, importlib.util, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/src"); sys.path.insert(0, "/home/user/quant/bot")
import nasdaq_bot as NB
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/v22"
spec = importlib.util.spec_from_file_location("fe22", f"{D}/src/final_engine.py"); W = importlib.util.module_from_spec(spec); spec.loader.exec_module(W)
m = W.market("NDX"); B = NB.PARAMS["bounce"]; P0 = {k: v for k, v in NB.PARAMS.items() if k != "bounce"}
e18, _ = W.run(m, **P0); e21, _ = W.run(m, **dict(P0, bounce=B))
P = m["P"].to_numpy(); idx = m["idx"]
s = pd.Series(W.bounce_signal(P, B), idx); a = pd.Series(P).rolling(250).mean().to_numpy()
for _, g in s[s].groupby((s != s.shift()).cumsum()[s]):
    i0 = e21.index.get_loc(g.index[0]) - 1; i1 = min(e21.index.get_loc(g.index[-1]) + 1, len(e21) - 1)
    r21 = e21.iloc[i1] / e21.iloc[i0] - 1; r18 = e18.iloc[i1] / e18.iloc[i0] - 1
    k = idx.get_loc(g.index[0]) - 1; lo_i = k - 19 + int(np.argmin(P[k - 19:k + 1]))
    print(f"{g.index[0]:%Y-%m-%d} 바닥→신호 {k - lo_i:2d}일 | v21 {r21 * 100:+6.1f}%  v18 {r18 * 100:+6.1f}%  차이 {(r21 - r18) * 100:+6.1f}%p {'느림' if k - lo_i > 16 else ''}")
