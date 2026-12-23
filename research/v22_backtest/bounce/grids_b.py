"""반등 규칙 넣은 엔진(연구 사본)으로, 규칙이 작동한 구간(+전후)만 주문표 격자 새로 계산. 나머지는 grids_v13v14s 재사용.
사용: python grids_b.py <g> <출력폴더>   (예: -0.15 grids_g15)"""
import os, sys, pickle, random, warnings
from multiprocessing import Pool
warnings.filterwarnings("ignore")
ENG = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce/eng"
sys.path.insert(0, ENG); sys.path.insert(1, "/home/user/quant/bot"); sys.path.insert(2, "/home/user/quant/src")
import numpy as np, pandas as pd
import final_engine as E, nasdaq_bot as NB
assert E.__file__.startswith(ENG)
G_ = float(sys.argv[1]); OUT = sys.argv[2]; os.makedirs(OUT, exist_ok=True)
CFG = dict(u=0.10, N=20, g=G_, hold=40, lag=1)
if len(sys.argv) > 3: CFG["slope"] = float(sys.argv[3])
M = None
def init():
    global M
    M = E.market("NDX"); NB.PARAMS = dict(NB.PARAMS, bounce=CFG)
def work(chunk):
    fn = os.path.join(OUT, f"g_{chunk[0]}.pkl")
    if os.path.exists(fn): return chunk[0], "skip"
    res = {str(M["idx"][k - 1].date()): NB.grid_targets(NB.slice_market(M, k)) for k in chunk}
    pickle.dump(res, open(fn + ".tmp", "wb")); os.replace(fn + ".tmp", fn)
    return chunk[0], "ok"
def same(a, b):
    return np.array_equal(a["x"], b["x"]) and np.allclose(a["tw"], b["tw"]) and np.allclose(a["pw"], b["pw"])
if __name__ == "__main__":
    m = E.market("NDX"); idx = m["idx"]
    bon = E.bounce_signal(m["P"].to_numpy(), CFG)
    # 오늘 종가가 신호를 바꿀 수 있는 날(신호 전날~) 포함: 켜진 날 -3 ~ 꺼진 날 +40
    need = set()
    on = np.where(bon)[0]
    for i in on:
        for k in range(i - 3, min(i + 41, len(idx))): need.add(k)
    st = pd.Timestamp("2010-02-11")
    ks = sorted(k + 1 for k in need if idx[k] >= st)              # slice_market(M, k) -> 마지막 날 idx[k-1]
    on_days = [idx[i].date() for i in on if idx[i] >= st]
    print(f"g {G_}: 신호 켜진 날 {len(on_days)}일 (2010~), 새로 계산할 날 {len(ks)}일", flush=True)
    chunks = [ks[i:i + 20] for i in range(0, len(ks), 20)]
    with Pool(4, initializer=init) as p:
        for i, (c, s) in enumerate(p.imap_unordered(work, chunks)):
            if i % 10 == 0: print("done", i + 1, "/", len(chunks), flush=True)
    # 나머지 날 무작위 40일: 새 엔진 격자 == 예전 격자인지
    old = {pd.Timestamp(k): v for f in sorted(os.listdir("/home/user/quant/grids_v13v14s")) for k, v in pickle.load(open(os.path.join("/home/user/quant/grids_v13v14s", f), "rb")).items()}
    rest = [k for k in range(1, len(idx) + 1) if idx[k - 1] >= st and (k - 1) not in need and idx[k - 1] in old]
    random.seed(1); smp = random.sample(rest, 40)
    init(); bad = [idx[k - 1].date() for k in smp if not same(NB.grid_targets(NB.slice_market(M, k)), old[idx[k - 1]])]
    print(f"나머지 날 표본 40일 중 예전 격자와 다른 날 {len(bad)}일 {bad[:10]}", flush=True)
    print("ALL DONE", flush=True)
