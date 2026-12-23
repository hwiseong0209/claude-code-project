"""v21 반등 사건별 특징 vs 결과 (나스닥100 1985~)"""
import sys, json, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/src"); sys.path.insert(0, "/home/user/quant/bot")
import final_engine as E, nasdaq_bot as NB
S = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
def ld(path):
    r = json.load(open(path))["chart"]["result"][0]
    s = pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
    return s[~s.index.duplicated(keep="last")]
ndx = ld(f"{S}/bounce/data/%5ENDX.json"); irx = ld("/home/user/quant/data/raw/yahoo/%5EIRX.json"); tnx = ld("/home/user/quant/data/raw/yahoo/%5ETNX.json")
vix = ld("/home/user/quant/data/raw/yahoo/%5EVIX.json")
idx = ndx.index; p = ndx.to_numpy(); n = len(p)
rate = (irx / 100).reindex(idx, method="ffill").fillna(0.04)
r1 = ndx.pct_change().fillna(0); tq = 3 * r1 - (2 * rate + 0.0095) / 252
a = pd.Series(p).rolling(250).mean().to_numpy(); a50 = pd.Series(p).rolling(50).mean().to_numpy()
ty = tnx.reindex(idx, method="ffill"); vx = vix.reindex(idx, method="ffill")
d = ndx.diff(); up = d.clip(lower=0).ewm(alpha=1/14, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean(); rsi = (100 - 100 / (1 + up / dn)).to_numpy()
hi252 = pd.Series(p).rolling(252, min_periods=1).max().to_numpy()
cfg = NB.PARAMS["bounce"]
raw = E.bounce_signal(p, dict(cfg, lag=0)); bon = E.bounce_signal(p, cfg)
rows = []
i = 1
while i < n:
    if bon[i] and not bon[i - 1]:
        j = i
        while j < n and bon[j]: j += 1
        k = i - 1                                   # 신호일
        lo_i = k - cfg["N"] + 1 + int(np.argmin(p[k - cfg["N"] + 1:k + 1]))
        days = list(range(i, j)); ex = min(j, n - 1)
        ent = next((dd for dd in days[2:] if r1.iloc[dd] <= 0), None)
        g = (1 + tq.iloc[ent + 1:ex + 1]).prod() - 1 if ent is not None else np.nan
        rows.append(dict(start=idx[i].date(), res=g * 100, n=len(days),
            depth=(p[lo_i] / a[lo_i] - 1) * 100, dd52=(p[lo_i] / hi252[lo_i] - 1) * 100, bdays=k - lo_i,
            gap=(p[k] / a[k] - 1) * 100, slope=(a[k] / a[k - 20] - 1) * 100, s50=(a50[k] / a50[k - 10] - 1) * 100,
            p50=(p[k] / a50[k] - 1) * 100, rsi=rsi[k], ty6=(ty.iloc[k] - ty.iloc[k - 126]), vix=vx.iloc[k], vixd=(vx.iloc[k] / vx.iloc[max(lo_i - 5, 0):lo_i + 1].max() - 1) * 100,
            open=j >= n))
        i = j
    i += 1
df = pd.DataFrame(rows); df.to_pickle(f"{S}/v22/events.pkl")
pd.set_option("display.width", 250)
print(df.drop(columns=["open"]).round(1).to_string(index=False))
