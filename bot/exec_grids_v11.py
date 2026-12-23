"""실행 백테스트용 격자: 봇과 똑같은 함수(nasdaq_bot.grid_targets)로 매일 계산해 저장 (재시작 가능)"""
import os, sys, pickle, warnings
from multiprocessing import Pool
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import pandas as pd
import nasdaq_bot as NB, final_engine as E

OUT = sys.argv[1]
START = sys.argv[2] if len(sys.argv) > 2 else "2010-02-11"
END = sys.argv[3] if len(sys.argv) > 3 else "2100-01-01"
M = None

def init():
    NB.PARAMS["ovl"] = getattr(E, os.environ.get("OVL", "V11"))
    NB.SHORT, NB.SHORT_K = os.environ.get("SHORT", "PSQ"), float(os.environ.get("SHORT_K", "1"))
    global M
    M = E.market("NDX")

def work(chunk):
    fn = os.path.join(OUT, f"g_{chunk[0]}.pkl")
    if os.path.exists(fn):
        return chunk[0], "skip"
    res = {}
    for k in chunk:
        res[str(M["idx"][k - 1].date())] = NB.grid_targets(NB.slice_market(M, k))
    pickle.dump(res, open(fn + ".tmp", "wb")); os.replace(fn + ".tmp", fn)
    return chunk[0], "ok"

if __name__ == "__main__":
    NB.PARAMS["ovl"] = getattr(E, os.environ.get("OVL", "V11"))
    NB.SHORT, NB.SHORT_K = os.environ.get("SHORT", "PSQ"), float(os.environ.get("SHORT_K", "1"))
    m = E.market("NDX"); idx = m["idx"]
    ks = [k for k in range(1, len(idx) + 1) if pd.Timestamp(START) <= idx[k - 1] <= pd.Timestamp(END)]
    chunks = [ks[i:i + 40] for i in range(0, len(ks), 40)]
    print("days", len(ks), "chunks", len(chunks), flush=True)
    with Pool(int(os.environ.get("NPROC", "4")), initializer=init) as p:
        for i, (c, s) in enumerate(p.imap_unordered(work, chunks)):
            if i % 10 == 0:
                print("done", i + 1, "/", len(chunks), flush=True)
    print("ALL DONE", flush=True)
