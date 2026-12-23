import sys, importlib.util, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/src"); sys.path.insert(0, "/home/user/quant/bot"); sys.path.insert(0, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/v22")
import nasdaq_bot as NB
from leader import px, NAS, BROAD, NAME
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/v22"
spec = importlib.util.spec_from_file_location("fe22", f"{D}/src/final_engine.py"); W = importlib.util.module_from_spec(spec); spec.loader.exec_module(W)
def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
m = W.market("NDX"); idx = m["idx"]
def chain(univ, look=252):
    p = px.reindex(px.index.union(idx)).ffill(); rl = p / p.shift(look) - 1; dr = p.pct_change()
    out = np.ones(len(p)); cur = None; names = []
    for i in range(1, len(p)):
        x = rl.iloc[i - 1][[t for t in univ if t in p.columns]].dropna()
        cur = x.idxmax() if len(x) else cur
        out[i] = out[i - 1] * (1 + (dr.iloc[i][cur] if cur is not None and not np.isnan(dr.iloc[i][cur]) else 0)); names.append(cur)
    return pd.Series(out, p.index).reindex(idx, method="ffill")
PER = (("2002-01-01", None, "02~"), ("2002-01-01", "2009-12-31", "02~09"), ("2010-02-12", None, "10~"), ("2018-01-01", None, "18~"), ("2022-01-01", None, "22~"), ("2024-12-01", None, "최근2년"))
VAR = [("v21(반도체 고정)", m), ("주도섹터(나스닥계열,1년)", dict(m, smh=chain(NAS))), ("주도섹터(나스닥계열,6개월)", dict(m, smh=chain(NAS, 126))), ("주도섹터(전체,1년)", dict(m, smh=chain(BROAD))), ("경보 없음", dict(m, smh=m["qqq"]))]
for nm, mm in VAR:
    e, _ = W.run(mm, **NB.PARAMS); mo = e.resample("ME").last().pct_change().dropna()
    print(f"{nm:22s}", " ".join(f"{l} {st(e, a, b)[0]:.1f}" for a, b, l in PER), f"| 낙폭02~ {st(e, '2002-01-01')[1]:.1f} 10~ {st(e, '2010-02-12')[1]:.1f} 최악달 {mo[mo.index >= '2002'].min() * 100:.1f}")
