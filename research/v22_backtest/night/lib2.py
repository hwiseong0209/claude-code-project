"""밤샘 탐색 v2: 이어 붙인 긴 역사 시장(옛 시대까지)으로 평가. 선택 = 나스닥100 2000~12 + 옛 시대가 D+RSI보다 나빠지면 벌점.
확인 = 2013~ 나스닥100, 2000~ 종합·S&P (선택에 안 씀)."""
import sys, pickle, warnings; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path[:0] = [f"{SP}/night"]
import numpy as np, pandas as pd, lib
from lib import SPACE, D0, rand, mutate, params, E, NB
MK, SL = {}, {}
WS = (1.0, 0.8, 0.7, 0.6, 0.5)
OLD = [("SPX", "1950", "1975"), ("SPX", "1976", "1999"), ("IXIC", "1972", "1989"), ("IXIC", "1990", "1999"), ("NDX", "1986", "1999")]
REF_OLD = -6.5      # D+RSI 옛 시대 평균 (연 + 0.5·MDD)
def init():
    MK.update(pickle.load(open(f"{SP}/night/long_mk.pkl", "rb")))
    dat = pd.read_pickle(f"{SP}/rot/data.pkl"); B, L = dat["B"], dat["L"]
    SL.update({"금1": B.GOLD, "금2": L.GOLD, "금채": (B.GOLD + B.BOND) / 2, "금2채": (L.GOLD + B.BOND) / 2})
def ste(e, a, b=None):
    x = e[a:b]; y = (x.index[-1] - x.index[0]).days / 365.25
    return ((x.iloc[-1] / x.iloc[0]) ** (1 / y) - 1) * 100, (x / x.cummax() - 1).min() * 100
def evaluate(g):
    p = params(g); EQ = {k: E.run(m, **p)[0] for k, m in MK.items()}
    old = {}
    for m, a, b in OLD:
        c, d = ste(EQ[m], a, b); old[f"{m}{a[2:]}_c"] = c; old[f"{m}{a[2:]}_m"] = d
    oldsc = float(np.mean([old[f"{m}{a[2:]}_c"] + 0.5 * old[f"{m}{a[2:]}_m"] for m, a, b in OLD]))
    ext = {}
    for k in ("IXIC", "SPX"):
        c, d = ste(EQ[k], "2000-01-03"); ext[f"{k}_c"] = c; ext[f"{k}_m"] = d
    r = EQ["NDX"].pct_change()["2000-01-03":].fillna(0); ix = r.index; rows = []
    for sn, s in SL.items():
        s = s.reindex(ix).fillna(0)
        for w in WS:
            if w == 1.0 and sn != "금1": continue
            x = (1 + (w * r + (1 - w) * s)).cumprod()
            a, b, c = ste(x, None), ste(x, None, "2012-12-31"), ste(x, "2013-01-01")
            rows.append(dict(sleeve=sn if w < 1 else "-", w=w, c00=a[0], m00=a[1], c0012=b[0], m0012=b[1], c13=c[0], m13=c[1], oldsc=oldsc, **ext, **old))
    return rows
def score_lam(row, lam):
    return row["c0012"] + lam * row["m0012"] - 1.0 * max(0.0, REF_OLD - row["oldsc"]) - 0.5 * max(0.0, -row["IXIC_m"] - 52.0)
