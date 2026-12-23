"""2000-01-03 ~ 2010-02-10 주문표 격자 (TQQQ 상장 전 = 실전 백테스트 2000~ 확장용).
사용: python grids_pre.py <출력폴더> <v21|D|Dmid>   (Dmid = 중간선거 해 1~11월 날만)"""
import os, sys, pickle, warnings
from multiprocessing import Pool
warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path[:0] = [f"{SP}/v22/deploy/src", "/home/user/quant/bot"]
import numpy as np, pandas as pd
import final_engine as E, nasdaq_bot as NB
assert E.__file__.startswith(SP)
OUT, VAR = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
OVL = dict(NB.PARAMS["ovl"])
if VAR in ("D", "Dmid"):
    OVL.update(rate=0.9, vol=1.7, vol_k=0.675, er=0.39, ext_k=0.6); sp = list(OVL["spike"]); sp[4] = 0.4; OVL["spike"] = tuple(sp)
if VAR == "Dmid": OVL["mid_k"] = 0.67
M = None
def init():
    global M
    E.LOADER = NB.live_loader; NB.PARAMS = dict(NB.PARAMS, ovl=OVL); M = E.market("NDX")
def work(chunk):
    fn = os.path.join(OUT, f"g_{chunk[0]:05d}.pkl")
    if os.path.exists(fn): return chunk[0], "skip"
    res = {str(M["idx"][k - 1].date()): NB.grid_targets(NB.slice_market(M, k)) for k in chunk}
    pickle.dump(res, open(fn + ".tmp", "wb")); os.replace(fn + ".tmp", fn); return chunk[0], "ok"
if __name__ == "__main__":
    init(); idx = M["idx"]; print(VAR, "ovl", OVL, flush=True)
    a, b = pd.Timestamp("2000-01-03"), pd.Timestamp("2010-02-10")
    ks = [k for k in range(1, len(idx) + 1) if a <= idx[k - 1] <= b and (VAR != "Dmid" or (idx[k - 1].year % 4 == 2 and idx[k - 1].month <= 11))]
    chunks = [ks[i:i + 20] for i in range(0, len(ks), 20)]; print("날", len(ks), "묶음", len(chunks), flush=True)
    with Pool(4, initializer=init) as p:
        for i, (c, s) in enumerate(p.imap_unordered(work, chunks)):
            if i % 10 == 0: print("done", i + 1, "/", len(chunks), flush=True)
    print("ALL DONE", flush=True)
