"""기준선: 전략(엔진 NDX) x 옆 자산 섞기(±5%p 밴드). 2000~ / 2000~12 / 2013~."""
import sys, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path[:0] = [f"{SP}/v22/deploy/src", "/home/user/quant/bot"]
import final_engine as E, nasdaq_bot as NB
E.LOADER = NB.live_loader; m = E.market("NDX")
OD = dict(NB.PARAMS["ovl"], rate=0.9, vol=1.7, vol_k=0.675, er=0.39, ext_k=0.6); sp = list(OD["spike"]); sp[4] = 0.4; OD["spike"] = tuple(sp)
D = dict(NB.PARAMS, ovl=OD); RS = dict(D, bear_full=False, gate_off=False)
S = {"v21": NB.PARAMS, "D": D, "D+RSI": RS}
SR = {k: E.run(m, **p)[0].pct_change() for k, p in S.items()}
dat = pd.read_pickle(f"{SP}/rot/data.pkl"); B, L, cash = dat["B"], dat["L"], dat["cash"]
GT = pd.read_pickle(f"{SP}/rot/R.pkl")["GT"]
SL = {"현금": cash, "금채(금+월말TMF)": GT, "금1배": B.GOLD, "금2배": L.GOLD, "장기채1배": B.BOND, "금1+장기채1 반반": (B.GOLD + B.BOND) / 2, "금2배+TMF 반반": (L.GOLD + L.BOND) / 2}
pd.to_pickle(dict(SR=SR, SL=SL), f"{SP}/night/base_series.pkl")
def mix(a, b, w, band=0.05, cost=0.002):
    A, Bb = a.to_numpy(), b.to_numpy(); ha, hb = w, 1 - w; out = np.zeros(len(A))
    for i in range(len(A)):
        t0 = ha + hb; ha *= 1 + A[i]; hb *= 1 + Bb[i]; t = ha + hb; out[i] = t / t0 - 1
        if abs(ha / t - w) > band: out[i] -= abs(ha / t - w) * cost; ha, hb = t * w, t * (1 - w)
        s = ha + hb; ha, hb = ha / s, hb / s
    return pd.Series(out, index=a.index)
def cm(r, a, b=None):
    r = r[a:b]; e = (1 + r).cumprod(); y = (e.index[-1] - e.index[0]).days / 365.25
    dd = e / e.cummax() - 1; return ((e.iloc[-1]) ** (1 / y) - 1) * 100, dd.min() * 100, dd.idxmin().date()
rows = []
for sn, sr in SR.items():
    for ln, lr in SL.items():
        for w in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4):
            if w == 1.0 and ln != "현금": continue
            ix = sr["2000-01-03":].index; r = mix(sr.reindex(ix).fillna(0), lr.reindex(ix).fillna(0), w) if w < 1 else sr["2000-01-03":].fillna(0)
            a, b, c = cm(r, "2000-01-03"), cm(r, "2000-01-03", "2012-12-31"), cm(r, "2013-01-01")
            rows.append(dict(전략=sn, 섞기=ln if w < 1 else "-", 전략비중=w, 연00=a[0], MDD00=a[1], MDD날=a[2], 연00_12=b[0], MDD00_12=b[1], 연13=c[0], MDD13=c[1]))
T = pd.DataFrame(rows); T.to_pickle(f"{SP}/night/base.pkl")
pd.set_option("display.width", 250)
print(T.round(1).sort_values(["전략", "섞기", "전략비중"], ascending=[True, True, False]).to_string(index=False))
