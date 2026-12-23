"""실행 백테스트: 반등 규칙 구간별로 v18 대비 얼마나 벌었나(상대 배수 변화), 그때 v18은 뭘 들고 있었나"""
import sys, importlib.util, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/src"); sys.path.insert(0, "/home/user/quant/bot")
import final_engine as E
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"
spec = importlib.util.spec_from_file_location("fe_b", f"{D}/eng/final_engine.py"); EB = importlib.util.module_from_spec(spec); spec.loader.exec_module(EB)
lab, g = sys.argv[1], float(sys.argv[2])
m = E.market("NDX"); idx = m["idx"]; P = m["P"]
bon = EB.bounce_signal(P.to_numpy(), dict(u=0.10, N=20, g=g, hold=40, lag=1))
new = pd.read_pickle(f"{D}/exec_{lab}.pkl"); base = pd.read_pickle(sys.argv[3])
j = new.index.intersection(base.index); rel = (new["eq"][j] / base["eq"][j])
on = pd.Series(bon, idx).reindex(j).fillna(False).astype(bool)
grp = (on != on.shift()).cumsum()[on]
rows = []
for _, d in on[on].groupby(grp):
    a, b = d.index[0], d.index[-1]
    ia, ib = j.get_loc(a), min(j.get_loc(b) + 5, len(j) - 1)
    pre = j[max(ia - 1, 0)]
    rows.append(dict(시작=a.date(), 끝=b.date(), 일수=len(d), 상대=(rel.iloc[ib] / rel.loc[pre] - 1) * 100,
                     QQQ=(P.reindex(j).iloc[ib] / P.reindex(j).loc[pre] - 1) * 100,
                     v18_TQQQ비중=float((base["ht"] * 0).reindex(d.index).mean()) if False else np.nan))
T = pd.DataFrame(rows).round(1); print(T.drop(columns=["v18_TQQQ비중"]).to_string(index=False))
print("이긴 구간", int((T.상대 > 0).sum()), "/", len(T), " 합(곱)", round((np.prod(1 + T.상대 / 100) - 1) * 100, 1), "%")
