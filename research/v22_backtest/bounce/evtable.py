"""반등 규칙(바닥 깊이 제한 없음) 모든 사건: 바닥 250선 이격, 신호일 RSI, 250선 기울기, 최고점 대비 낙폭, 엔진 v18 대비 상대 성과"""
import sys, importlib.util, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/src"); sys.path.insert(0, "/home/user/quant/bot")
import final_engine as E, nasdaq_bot as NB
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"
spec = importlib.util.spec_from_file_location("fe_b", f"{D}/eng/final_engine.py"); EB = importlib.util.module_from_spec(spec); spec.loader.exec_module(EB)
def rsi(s, n=14):
    d = s.diff(); u = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); w = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + u / w)
m = E.market("NDX"); base, _ = E.run(m, **NB.PARAMS)
cfg = dict(u=0.10, N=20, g=-9.0, hold=40, lag=1); mb = EB.market("NDX"); eq, _ = EB.run(mb, **dict(NB.PARAMS, bounce=cfg))
P = mb["P"]; v = P.to_numpy(); ma = P.rolling(250).mean().to_numpy(); R = rsi(P).to_numpy(); ath = P.cummax().to_numpy()
bon = pd.Series(EB.bounce_signal(v, cfg), mb["idx"])
j_ = eq.index.intersection(base.index); rel = eq[j_] / base[j_]; on = bon.reindex(j_).fillna(False).astype(bool)
rows = []
for _, d in on[on].groupby((on != on.shift()).cumsum()[on]):
    a, b = d.index[0], d.index[-1]; ia, ib = j_.get_loc(a), min(j_.get_loc(b) + 5, len(j_) - 1)
    t = P.index.get_loc(a) - 1                                     # 신호 결정일(lag1)
    lo = t - 19 + int(np.argmin(v[t - 19:t + 1]))
    rows.append(dict(시작=a.date(), 일수=len(d), 바닥이격=v[lo] / ma[lo] - 1, 신호RSI=R[t], 신호일이격=v[t] / ma[t] - 1,
                     기울기=ma[t] / ma[t - 20] - 1, 고점대비=v[lo] / ath[lo] - 1, 상대=rel.iloc[ib] / rel.iloc[max(ia - 1, 0)] - 1))
T = pd.DataFrame(rows); pd.set_option("display.width", 200)
print((T.assign(**{c: (T[c] * 100).round(1) for c in ["바닥이격", "신호일이격", "기울기", "고점대비", "상대"]}).assign(신호RSI=T.신호RSI.round(0))).to_string(index=False))
T.to_pickle(f"{D}/evtable.pkl")
