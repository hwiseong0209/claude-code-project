"""D + 중간선거 해(1~9월 상승장 롱 ×0.67): 그 해 1/1~11/30만 새로 계산, 나머지는 D 격자 재사용 + 표본 40일 같은지 확인."""
import os, sys, pickle, random, warnings
from multiprocessing import Pool
warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path[:0] = [f"{SP}/v22/deploy/src", "/home/user/quant/bot"]
import numpy as np, pandas as pd
import final_engine as E, nasdaq_bot as NB, exec_bt as X
assert E.__file__.startswith(SP)
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
OVL = dict(NB.PARAMS["ovl"], rate=0.9, vol=1.7, vol_k=0.675, er=0.39, ext_k=0.6, mid_k=0.67)
sp = list(OVL["spike"]); sp[4] = 0.4; OVL["spike"] = tuple(sp)
M = None
def init():
    global M
    E.LOADER = NB.live_loader; NB.PARAMS = dict(NB.PARAMS, ovl=OVL); M = E.market("NDX")
def work(chunk):
    fn = os.path.join(OUT, f"g_{chunk[0]}.pkl")
    if os.path.exists(fn): return chunk[0], "skip"
    res = {str(M["idx"][k - 1].date()): NB.grid_targets(NB.slice_market(M, k)) for k in chunk}
    pickle.dump(res, open(fn + ".tmp", "wb")); os.replace(fn + ".tmp", fn); return chunk[0], "ok"
def same(a, b): return np.array_equal(a["x"], b["x"]) and np.allclose(a["tw"], b["tw"]) and np.allclose(a["pw"], b["pw"])
if __name__ == "__main__":
    init(); idx = M["idx"]
    need = [k for k in range(1, len(idx) + 1) if idx[k - 1] >= pd.Timestamp("2010-02-11") and idx[k - 1].year % 4 == 2 and idx[k - 1].month <= 11]
    chunks = [need[i:i + 20] for i in range(0, len(need), 20)]; print("새로 계산", len(need), "일", flush=True)
    with Pool(4, initializer=init) as p:
        for i, (c, s) in enumerate(p.imap_unordered(work, chunks)):
            if i % 10 == 0: print("done", i + 1, "/", len(chunks), flush=True)
    GD = X.load_grids(f"{SP}/v22/grids_D"); ns = set(need)
    rest = [k for k in range(1, len(idx) + 1) if idx[k - 1] >= pd.Timestamp("2010-02-11") and k not in ns and idx[k - 1] in GD]
    random.seed(2); smp = random.sample(rest, 40) + [k for k in rest if idx[k - 1].month == 12 and idx[k - 1].year % 4 == 2][:10]
    bad = [idx[k - 1].date() for k in smp if not same(NB.grid_targets(NB.slice_market(M, k)), GD[idx[k - 1]])]
    print(f"나머지 날 표본 {len(smp)}일 중 D 격자와 다른 날 {len(bad)}일 {bad[:10]}", flush=True); print("ALL DONE", flush=True)
