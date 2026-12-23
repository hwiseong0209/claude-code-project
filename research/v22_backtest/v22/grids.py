"""v22 후보(D: 보호장치 숫자 조정)로 2010-02-11~ 모든 날 주문표 격자 다시 계산. 사용: python grids.py <출력폴더>"""
import os, sys, pickle, warnings
from multiprocessing import Pool
warnings.filterwarnings("ignore")
sys.path[:0] = ["/home/user/quant/src", "/home/user/quant/bot"]
import numpy as np, pandas as pd
import final_engine as E, nasdaq_bot as NB
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
OVL = dict(NB.PARAMS["ovl"], rate=0.9, vol=1.7, vol_k=0.675, er=0.39, ext_k=0.6)
sp = list(OVL["spike"]); sp[4] = 0.4; OVL["spike"] = tuple(sp)
M = None
def init():
    global M
    E.LOADER = NB.live_loader
    NB.PARAMS = dict(NB.PARAMS, ovl=OVL); M = E.market("NDX")
def work(chunk):
    fn = os.path.join(OUT, f"g_{chunk[0]}.pkl")
    if os.path.exists(fn): return chunk[0], "skip"
    res = {str(M["idx"][k - 1].date()): NB.grid_targets(NB.slice_market(M, k)) for k in chunk}
    pickle.dump(res, open(fn + ".tmp", "wb")); os.replace(fn + ".tmp", fn)
    return chunk[0], "ok"
if __name__ == "__main__":
    init(); idx = M["idx"]
    print("ovl", OVL, flush=True)
    ks = [k for k in range(1, len(idx) + 1) if idx[k - 1] >= pd.Timestamp("2010-02-11")]
    chunks = [ks[i:i + 20] for i in range(0, len(ks), 20)]
    print("날", len(ks), "묶음", len(chunks), "마지막", idx[-1].date(), flush=True)
    with Pool(4, initializer=init) as p:
        for i, (c, s) in enumerate(p.imap_unordered(work, chunks)):
            if i % 10 == 0: print("done", i + 1, "/", len(chunks), flush=True)
    print("ALL DONE", flush=True)
