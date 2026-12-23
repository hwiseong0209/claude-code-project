"""D + 중간선거 + RSI v13식(하락장 RSI 매수: 12개월 수익>현금일 때만, 두 번에 나눠): 2000-01-03~ 중
최근 60거래일 안에 하락장이었던 날만 새로 계산, 나머지는 D+mid 격자 재사용 + 표본 비교. 사용: grids_rsi.py <출력>"""
import os, sys, pickle, random, warnings
from multiprocessing import Pool
warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path[:0] = [f"{SP}/v22/deploy/src", "/home/user/quant/bot"]
import numpy as np, pandas as pd
import final_engine as E, nasdaq_bot as NB, exec_bt as X
assert E.__file__.startswith(SP)
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
OVL = dict(NB.PARAMS["ovl"], rate=0.9, vol=1.7, vol_k=0.675, er=0.39, ext_k=0.6, mid_k=0.67); sp = list(OVL["spike"]); sp[4] = 0.4; OVL["spike"] = tuple(sp)
EXTRA = dict(bear_full=False, gate_off=False)
M = None
def init():
    global M
    E.LOADER = NB.live_loader; NB.PARAMS = dict(NB.PARAMS, ovl=OVL, **EXTRA); M = E.market("NDX")
def work(chunk):
    fn = os.path.join(OUT, f"g_{chunk[0]:05d}.pkl")
    if os.path.exists(fn): return chunk[0], "skip"
    res = {str(M["idx"][k - 1].date()): NB.grid_targets(NB.slice_market(M, k)) for k in chunk}
    pickle.dump(res, open(fn + ".tmp", "wb")); os.replace(fn + ".tmp", fn); return chunk[0], "ok"
def same(a, b): return np.array_equal(a["x"], b["x"]) and np.allclose(a["tw"], b["tw"]) and np.allclose(a["pw"], b["pw"])
if __name__ == "__main__":
    init(); idx = M["idx"]
    _, info = E.run(M, **NB.PARAMS); bear = info["ind"]["bear"].reindex(idx).fillna(False).astype(bool)
    near = bear.astype(int).rolling(60, min_periods=1).max().astype(bool)
    a = pd.Timestamp("2000-01-03")
    need = [k for k in range(1, len(idx) + 1) if idx[k - 1] >= a and near.iloc[k - 1]]
    chunks = [need[i:i + 20] for i in range(0, len(need), 20)]; print("새로 계산", len(need), "일 / 전체", sum(idx >= a), flush=True)
    with Pool(4, initializer=init) as p:
        for i, (c, s) in enumerate(p.imap_unordered(work, chunks)):
            if i % 10 == 0: print("done", i + 1, "/", len(chunks), flush=True)
    G0 = {}
    for d in ("v22/pre_D", "v22/pre_Dmid", "v22/grids_D", "v22/grids_mid"): G0.update(X.load_grids(f"{SP}/{d}"))
    ns = set(need); rest = [k for k in range(1, len(idx) + 1) if idx[k - 1] >= a and k not in ns and idx[k - 1] in G0]
    random.seed(3); smp = random.sample(rest, min(60, len(rest)))
    bad = [idx[k - 1].date() for k in smp if not same(NB.grid_targets(NB.slice_market(M, k)), G0[idx[k - 1]])]
    print(f"나머지 날 표본 {len(smp)}일 중 D+mid 격자와 다른 날 {len(bad)}일 {bad[:10]}", flush=True); print("ALL DONE", flush=True)
