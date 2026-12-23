import sys, json, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/src"); sys.path.insert(0, "/home/user/quant/bot")
import nasdaq_bot as NB
S = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
def ld(path):
    r = json.load(open(path))["chart"]["result"][0]
    s = pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
    return s[~s.index.duplicated(keep="last")]
ev = pd.read_pickle(f"{S}/v22/events.pkl")
irx = ld("/home/user/quant/data/raw/yahoo/%5EIRX.json"); tnx = ld("/home/user/quant/data/raw/yahoo/%5ETNX.json"); fvx = ld("/home/user/quant/data/raw/yahoo/%5EFVX.json")
print("IRX", irx.index[0].date(), irx.index[-1].date(), "TNX", tnx.index[0].date(), "FVX", fvx.index[0].date())
ndx = ld(f"{S}/bounce/data/%5ENDX.json"); idx = ndx.index
def chg(s, d, k):
    s = s.reindex(idx, method="ffill"); i = idx.searchsorted(pd.Timestamp(d)) - 1; return s.iloc[i] - s.iloc[i - k]
rows = []
for _, r in ev.iterrows():
    d = r.start
    rows.append(dict(start=d, res=r.res, irx1=chg(irx, d, 21), irx3=chg(irx, d, 63), irx6=chg(irx, d, 126), irx12=chg(irx, d, 252), tnx6=chg(tnx, d, 126), fvx6=chg(fvx, d, 126), lvl=irx.reindex(idx, method="ffill").iloc[idx.searchsorted(pd.Timestamp(d)) - 1]))
df = pd.DataFrame(rows); pd.set_option("display.width", 200); print(df.round(2).to_string(index=False))
lv = NB.live_loader("^IRX")["chart"]["result"][0]
s = pd.Series(lv["indicators"]["quote"][0]["close"], pd.to_datetime(lv["timestamp"], unit="s").normalize()).dropna()
print("지금 IRX", s.index[-1].date(), f"{s.iloc[-1]:.2f}", "1개월", f"{s.iloc[-1] - s.iloc[-22]:+.2f}", "3개월", f"{s.iloc[-1] - s.iloc[-64]:+.2f}", "6개월", f"{s.iloc[-1] - s.iloc[-127]:+.2f}", "12개월", f"{s.iloc[-1] - s.iloc[-253]:+.2f}")
