import sys, importlib.util, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/src"); sys.path.insert(0, "/home/user/quant/bot")
import nasdaq_bot as NB
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/v22"
spec = importlib.util.spec_from_file_location("fe22", f"{D}/src/final_engine.py"); W = importlib.util.module_from_spec(spec); spec.loader.exec_module(W)
def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
m = W.market("NDX"); B = NB.PARAMS["bounce"]; P0 = {k: v for k, v in NB.PARAMS.items() if k != "bounce"}
idx = m["idx"]; irx = (m["cash"] * 252 * 100) if False else None
import json
r = json.load(open("/home/user/quant/data/raw/yahoo/%5EIRX.json"))["chart"]["result"][0]
ir = pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna(); ir = ir[~ir.index.duplicated(keep="last")].reindex(idx, method="ffill")
pp = dict(W.DEFAULT, **P0); ind = W.indicators(m, pp)
s21 = pd.Series(W.bounce_signal(m["P"].to_numpy(), B), idx)
print("사건별 신호일 지표:")
for _, g in s21[s21].groupby((s21 != s21.shift()).cumsum()[s21]):
    k = idx.get_loc(g.index[0]) - 1
    print(f"  {idx[k]:%Y-%m-%d} 단기금리3개월 {ir.iloc[k] - ir.iloc[k - 63]:+.2f} 반도체경보 {bool(ind['semi'].iloc[k])} 분산일 {bool(ind['dist'].iloc[k])} 변동성 {ind['rv'].iloc[k] * 100:.0f}%")
PER = (("2002-01-01", None, "02~"), ("2002-01-01", "2009-12-31", "02~09"), ("2010-02-12", None, "10~"), ("2018-01-01", None, "18~"), ("2022-01-01", None, "22~"), ("2024-12-01", None, "최근2년"))
d3 = (ir - ir.shift(63)).to_numpy()
for nm, prm in [("v21", dict(P0, bounce=B))] + [(f"단기금리3개월≥{t}", dict(P0, bounce=dict(B, block=np.nan_to_num(d3, nan=0) >= t))) for t in (0.20, 0.25, 0.30, 0.40, 0.50)]:
    e, _ = W.run(m, **prm); mo = e.resample("ME").last().pct_change().dropna()
    print(f"{nm:14s}", " ".join(f"{l} {st(e, a, b)[0]:.1f}" for a, b, l in PER), f"| 낙폭10~ {st(e, '2010-02-12')[1]:.1f} 최악달 {mo[mo.index >= '2002'].min() * 100:.1f}")
