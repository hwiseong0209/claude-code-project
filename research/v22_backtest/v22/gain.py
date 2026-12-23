import sys, importlib.util, json, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/src"); sys.path.insert(0, "/home/user/quant/bot")
import nasdaq_bot as NB
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/v22"
spec = importlib.util.spec_from_file_location("fe22", f"{D}/src/final_engine.py"); W = importlib.util.module_from_spec(spec); spec.loader.exec_module(W)
m = W.market("NDX"); B = NB.PARAMS["bounce"]; P0 = {k: v for k, v in NB.PARAMS.items() if k != "bounce"}; idx = m["idx"]
r = json.load(open(f"{D}/data/IRX_long.json"))["chart"]["result"][0]
ir = pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna(); ir = ir[~ir.index.duplicated(keep="last")].reindex(idx, method="ffill")
d3 = (ir - ir.shift(63)).fillna(0).to_numpy()
e21, _ = W.run(m, **dict(P0, bounce=B)); e22, _ = W.run(m, **dict(P0, bounce=dict(B, block=d3 >= 0.30)))
y21 = e21.resample("YE").last().pct_change(); y22 = e22.resample("YE").last().pct_change()
dif = (y22 - y21).dropna(); print("연도별 차이(%p, 0 아닌 해):", " ".join(f"{d.year}:{v * 100:+.1f}" for d, v in dif.items() if abs(v) > 0.0005))
for a in ("2002-01-01", "2010-02-12"):
    x21 = e21[a:]; x22 = e22[a:]; print(a, "2천만원 →", f"v21 {2000 * x21.iloc[-1] / x21.iloc[0]:,.0f}만원  금리기준 {2000 * x22.iloc[-1] / x22.iloc[0]:,.0f}만원  ({(x22.iloc[-1] / x22.iloc[0]) / (x21.iloc[-1] / x21.iloc[0]):.2f}배)")
s = pd.Series(W.bounce_signal(m["P"].to_numpy(), dict(B, block=d3 >= 0.30)), idx); print("막힌 뒤 반등 목록:", " ".join(f"{g.index[0]:%Y-%m-%d}" for _, g in s[s].groupby((s != s.shift()).cumsum()[s])))
