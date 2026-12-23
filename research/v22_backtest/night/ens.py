"""앙상블: 여러 설정의 목표 비중 평균(= 매일 수익 평균). 탐색 상위(옛 시대 OK) 중에서 2000~12 점수로 하나씩 더해 감 → 2013~·옛 시대로 확인."""
import sys, json, glob, pickle, warnings; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path.insert(0, f"{SP}/night")
import numpy as np, pandas as pd, lib2
lib2.init(); E = lib2.E
d = pd.concat([pd.read_csv(f) for f in glob.glob(f"{SP}/night/evo5*.csv")], ignore_index=True)
d = d[d["err"].isna()] if "err" in d else d
w1 = d[(d.w == 1.0) & (d.oldsc >= -7.5) & (d.IXIC_m >= -55)].drop_duplicates(subset=["c00", "m00"])
cand = set()
for lam in (0.5, 1.0, 1.5, 2.0, 3.0):
    cand |= set(w1.assign(s=w1.c0012 + lam * w1.m0012).sort_values("s", ascending=False).head(12).i)
cfg = {}
for f in glob.glob(f"{SP}/night/evo5*_cfg.jsonl"):
    for line in open(f):
        z = json.loads(line)
        if z["i"] in cand: cfg[z["i"]] = z["g"]
cfg = {"D+RSI": lib2.D0, **{str(k): {**lib2.D0, **v} for k, v in cfg.items()}}
print("후보", len(cfg), flush=True)
R = {}
for k, g in cfg.items():
    p = lib2.params(g); R[k] = {m: E.run(mk, **p)[0].pct_change().fillna(0) for m, mk in lib2.MK.items()}
def ste(r, a, b=None):
    x = (1 + r[a:b]).cumprod(); y = (x.index[-1] - x.index[0]).days / 365.25
    return ((x.iloc[-1]) ** (1 / y) - 1) * 100, (x / x.cummax() - 1).min() * 100
ERAS = [("NDX", "2000-01-03", "2012-12-31"), ("NDX", "2013-01-01", None), ("NDX", "2000-01-03", None), ("IXIC", "2000-01-03", None), ("SPX", "2000-01-03", None),
        ("SPX", "1950", "1975"), ("SPX", "1976", "1999"), ("IXIC", "1972", "1989"), ("IXIC", "1990", "1999"), ("NDX", "1986", "1999")]
def ev(keys):
    out = []
    for m, a, b in ERAS:
        r = sum(R[k][m] for k in keys) / len(keys); out.append(ste(r, a, b))
    return out
def sel(o): return o[0][0] + 1.5 * o[0][1]
def old(o): return np.mean([c + 0.5 * mm for c, mm in o[5:]])
hdr = "NDX00~12 | NDX13~ | NDX00~ | IXIC00~ | SPX00~ | SPX50~75 | SPX76~99 | IXIC72~89 | IXIC90~99 | NDX86~99"
def show(nm, o): print(f"{nm:40s} " + " | ".join(f"{c:5.1f}/{mm:4.0f}" for c, mm in o) + f" | 옛 {old(o):.1f}", flush=True)
print(" " * 41 + hdr)
for k in ["D+RSI"] + sorted(set(cfg) - {"D+RSI"}, key=lambda k: -sel(ev([k])))[:6]: show(k, ev([k]))
for start in (["D+RSI"], []):
    ens = list(start)
    for step in range(5):
        best = None
        for k in cfg:
            if k in ens: continue
            o = ev(ens + [k]); s = sel(o) - 2.0 * max(0, -6.5 - old(o))
            if best is None or s > best[0]: best = (s, k, o)
        ens.append(best[1]); show(f"앙상블 {len(ens)}개 (+{best[1]})", best[2])
