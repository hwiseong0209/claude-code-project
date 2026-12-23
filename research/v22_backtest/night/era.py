"""후보 설정을 옛 시대(학습에 안 쓴 데이터)로 확인. 사용: era.py <설정id,...>  (기준: v21, D0=D+RSI)"""
import sys, os, json, glob, time, pickle, warnings; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path.insert(0, f"{SP}/night")
import numpy as np, pandas as pd, lib
E, NB = lib.E, lib.NB
CACHE = f"{SP}/night/long_mk.pkl"   # 이어 붙인 긴 역사 (NDX 1985~ QQQ←지수, SPX 1927~ SPY←지수, IXIC 1971~)
if os.path.exists(CACHE): MK = pickle.load(open(CACHE, "rb"))
else:
    MK = {}
    for nm, tgt in (("NDX", "%5ENDX"), ("IXIC", "%5EIXIC"), ("SPX", "%5EGSPC")):
        _c = {}
        def loader(t, tgt=tgt, _c=_c):
            tt = tgt if t == "%5EIXIC" else t
            if tt not in _c: _c[tt] = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tt}?period1=-1420070400&period2={int(time.time())}&interval=1d")
            return _c[tt]
        E.LOADER = loader; MK[nm] = E.market("IXIC")
    pickle.dump(MK, open(CACHE, "wb"))
def st(e, a, b):
    x = e[a:b]; y = (x.index[-1] - x.index[0]).days / 365.25
    return ((x.iloc[-1] / x.iloc[0]) ** (1 / y) - 1) * 100, (x / x.cummax() - 1).min() * 100
ERAS = [("SPX", "1950", "1975"), ("SPX", "1976", "1999"), ("IXIC", "1972", "1989"), ("IXIC", "1990", "1999"), ("NDX", "1986", "1999"),
        ("NDX", "2000", "2012"), ("NDX", "2013", "2026"), ("IXIC", "2000", "2026"), ("SPX", "2000", "2026")]
cfg = {}
for f in glob.glob(f"{SP}/night/evo*_cfg.jsonl"):
    for line in open(f):
        z = json.loads(line); cfg[z["i"]] = z["g"]
ids = [int(x) for x in sys.argv[1].split(",")] if len(sys.argv) > 1 else []
C = {"v21": NB.PARAMS, "D+RSI": lib.params(lib.D0)}
for i in ids: C[str(i)] = lib.params({**lib.D0, **cfg[i]})
print("설정 | " + " | ".join(f"{m} {a[2:]}~{b[2:]}" for m, a, b in ERAS) + " | 옛시대 최악MDD")
for nm, p in C.items():
    eq = {k: E.run(m, **p)[0] for k, m in MK.items()}
    cells = []; worst = 0
    for m, a, b in ERAS:
        c, d = st(eq[m], a, b); cells.append(f"{c:5.1f}/{d:4.0f}")
        if int(b) < 2000: worst = min(worst, d)
    print(f"{nm:10s} | " + " | ".join(cells) + f" | {worst:.0f}", flush=True)
