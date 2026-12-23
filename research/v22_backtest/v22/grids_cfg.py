"""임의 설정의 주문표 격자 (실전 백테스트용). 사용: grids_cfg.py <출력폴더> <설정.json> <시작일> <끝일> <일꾼>
설정.json = night 탐색 설정(g). 엔진 = 배포용 엔진(v22/deploy/src), 시장 = 봇과 같은 live_loader."""
import os, sys, json, pickle, warnings
from multiprocessing import Pool
warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path[:0] = [f"{SP}/v22/deploy/src", "/home/user/quant/bot"]
import numpy as np, pandas as pd
import final_engine as E, nasdaq_bot as NB
assert E.__file__.startswith(SP)
OUT, CF, A, B, NW = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5]); os.makedirs(OUT, exist_ok=True)
G = json.load(open(CF))
def build_params():
    sys.path.insert(0, f"{SP}/night")
    import lib                                      # lib.params(g): NB.PARAMS 위에 설정 얹기 (nx 없으면 배포 엔진과 동일)
    p = lib.params({**lib.D0, **G}); assert "nx" not in p, "nx 규칙은 배포 엔진에 없음"
    return p
M = None
def init():
    global M
    E.LOADER = NB.live_loader; NB.PARAMS = build_params(); M = E.market("NDX")
def work(chunk):
    fn = os.path.join(OUT, f"g_{chunk[0]:05d}.pkl")
    if os.path.exists(fn): return chunk[0], "skip"
    res = {str(M["idx"][k - 1].date()): NB.grid_targets(NB.slice_market(M, k)) for k in chunk}
    pickle.dump(res, open(fn + ".tmp", "wb")); os.replace(fn + ".tmp", fn); return chunk[0], "ok"
if __name__ == "__main__":
    init(); idx = M["idx"]; print("설정", G, flush=True); print("PARAMS 키", sorted(NB.PARAMS), flush=True)
    a, b = pd.Timestamp(A), pd.Timestamp(B)
    ks = [k for k in range(1, len(idx) + 1) if a <= idx[k - 1] <= b]
    chunks = [ks[i:i + 20] for i in range(0, len(ks), 20)]; print("날", len(ks), "묶음", len(chunks), flush=True)
    with Pool(NW, initializer=init) as p:
        for i, (c, s) in enumerate(p.imap_unordered(work, chunks)):
            if i % 10 == 0: print("done", i + 1, "/", len(chunks), flush=True)
    print("ALL DONE", flush=True)
