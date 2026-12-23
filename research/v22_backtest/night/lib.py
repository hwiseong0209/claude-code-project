"""밤샘 탐색 공통: 후보 뽑기·변이·평가."""
import sys, json, copy, warnings; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path[:0] = [f"{SP}/night/eng", "/home/user/quant/bot"]
import numpy as np, pandas as pd
import final_engine as E, nasdaq_bot as NB
MK, SL = {}, {}
WS = (1.0, 0.8, 0.7, 0.6, 0.5)
def init():
    global MK, SL
    E.LOADER = NB.live_loader
    MK.update({k: E.market(k) for k in ("NDX", "IXIC", "SPX")})
    dat = pd.read_pickle(f"{SP}/rot/data.pkl"); B, L = dat["B"], dat["L"]
    SL.update({"금1": B.GOLD, "금2": L.GOLD, "금채": (B.GOLD + B.BOND) / 2, "금2채": (L.GOLD + B.BOND) / 2})
def st(r):
    e = (1 + r).cumprod(); y = (e.index[-1] - e.index[0]).days / 365.25
    return (((e.iloc[-1]) ** (1 / y) - 1) * 100 if e.iloc[-1] > 0 else -100.0), (e / e.cummax() - 1).min() * 100
# 탐색 공간: (이름, 값들) — 값은 이산 격자
SPACE = dict(er=[0.3, 0.35, 0.39, 0.42, 0.45, 0.5], ext=[1.1, 1.15, 1.2, 1.25, 1.3], ext_k=[0.3, 0.4, 0.5, 0.6, 0.7, 0.85, 1.0],
             vol=[1.2, 1.4, 1.5, 1.7, 1.9, 2.2], vol_k=[0.3, 0.4, 0.5, 0.6, 0.675, 0.8, 1.0], vts_k=[0.2, 0.35, 0.5, 0.7, 1.0],
             rate=[0.6, 0.75, 0.9, 1.0, 1.2, 1.4], rate_k=[0.2, 0.35, 0.5, 0.7, 1.0], adx=[15.0, 20.0, 25.0, 30.0],
             short_k=[0.0, 1.0, 1.5, 2.0], floor=[0.0, 3.0], santa=[True, False], spk=[0.0, 0.2, 0.4, 0.6, 0.8, 1.0],
             vt=[0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7], band=[0.1, 0.25, 0.4, 0.6], rsi=["v21", "v13", "off"],
             rsi_thr=[20.0, 25.0, 30.0, 35.0], rsi_stop=[0.15, 0.2, 0.3, 0.4], tp=[0.05, 0.07, 0.1, 0.15],
             bounce=[None, 20, 40, 60], semi=[True, False], cap=[None, 1.5, 2.0, 2.5],
             n50=[None, 20, 50, 100, 150], k50=[0.2, 0.35, 0.5, 0.65, 0.8], dd=[None, 0.05, 0.08, 0.1, 0.15], kdd=[0.2, 0.35, 0.5, 0.65, 0.8],
             r20=[None, 0.04, 0.06, 0.08, 0.1], rn=[5, 10, 20], kr=[0.2, 0.35, 0.5, 0.65, 0.8],
             erb=[None, 0.1, 0.15, 0.2, 0.3], ern=[20, 40, 60, 120], kerb=[0.2, 0.35, 0.5, 0.65, 0.8], sl=[None, 20, 50, 100], ksl=[0.2, 0.35, 0.5, 0.65, 0.8])
D0 = dict(er=0.39, ext=1.2, ext_k=0.6, vol=1.7, vol_k=0.675, vts_k=0.5, rate=0.9, rate_k=0.5, adx=20.0, short_k=2.0, floor=3.0, santa=True, spk=0.4,
          vt=0.6, band=0.25, rsi="v13", rsi_thr=30.0, rsi_stop=0.3, tp=0.07, bounce=40, semi=True, cap=None, n50=None, k50=0.5, dd=None, kdd=0.5, r20=None, rn=20, kr=0.5, erb=None, ern=60, kerb=0.5, sl=None, ksl=0.5)
def rand(rng): return {k: v[rng.integers(len(v))] for k, v in SPACE.items()}
def mutate(g, rng, n=None):
    g = dict(g); keys = list(SPACE)
    for k in rng.choice(keys, size=n or int(rng.integers(1, 4)), replace=False):
        vs = SPACE[k]; j = vs.index(g[k]) if g[k] in vs else 0
        j = int(np.clip(j + rng.choice([-1, 1]), 0, len(vs) - 1)) if rng.random() < 0.7 else int(rng.integers(len(vs)))
        g[k] = vs[j]
    return g
def params(g):
    o = dict(NB.PARAMS["ovl"]); o.update({k: g[k] for k in ("er", "ext", "ext_k", "vol", "vol_k", "vts_k", "rate", "rate_k", "adx", "short_k", "floor", "santa")})
    sp = list(o["spike"]); sp[4] = g["spk"]; o["spike"] = tuple(sp)
    p = dict(NB.PARAMS, ovl=o, vt=g["vt"], band=g["band"], rsi_thr=g["rsi_thr"], rsi_stop=g["rsi_stop"], tp=g["tp"])
    if g["rsi"] == "v13": p.update(bear_full=False, gate_off=False)
    if g["rsi"] == "off": p.update(rsi=False)
    if g["bounce"]: p["bounce"] = dict(NB.PARAMS["bounce"], hold=g["bounce"])
    else: p.pop("bounce", None)
    if not g["semi"]: p.pop("semi", None)
    nx = {}
    if g["cap"]: nx["cap"] = g["cap"]
    if g["n50"]: nx.update(n50=g["n50"], k50=g["k50"])
    if g["dd"]: nx.update(dd=g["dd"], kdd=g["kdd"])
    if g["r20"]: nx.update(r20=g["r20"], rn=g["rn"], kr=g["kr"])
    if g.get("erb"): nx.update(erb=g["erb"], ern=g["ern"], kerb=g["kerb"])
    if g.get("sl"): nx.update(sl=g["sl"], ksl=g["ksl"])
    if nx: p["nx"] = nx
    return p
def evaluate(g):
    p = params(g); R = {}
    for k, m in MK.items():
        R[k] = E.run(m, **p)[0].pct_change()["2000-01-03":].fillna(0)
    rows = []; r = R["NDX"]; ix = r.index
    ext = {f"{k}_{a}": v for k in ("IXIC", "SPX") for a, v in zip(("c", "m"), st(R[k]))}
    for sn, s in SL.items():
        s = s.reindex(ix).fillna(0)
        for w in WS:
            if w == 1.0 and sn != "금1": continue
            x = w * r + (1 - w) * s
            a, b, c = st(x), st(x[:"2012-12-31"]), st(x["2013-01-01":])
            rows.append(dict(sleeve=sn if w < 1 else "-", w=w, c00=a[0], m00=a[1], c0012=b[0], m0012=b[1], c13=c[0], m13=c[1], **ext))
    return rows
def score_sel(row, lam=1.5):     # 선택 점수: 2000~12만 (연수익 − λ·|MDD|)
    return row["c0012"] + lam * row["m0012"]

def score_lam(row, lam):    # 파레토용: 2000~12 (연 − λ|MDD|) − 다른 시장(종합) MDD가 −50%보다 나쁘면 벌점
    return row["c0012"] + lam * row["m0012"] - 0.5 * max(0.0, -row["IXIC_m"] - 50.0)
